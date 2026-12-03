"""Open the local four-experiment console. No network access to the control API."""
from __future__ import annotations

import argparse
import csv
import hashlib
from itertools import islice
import json
import mimetypes
import os
import re
import socket
import subprocess
import threading
import tempfile
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit
from urllib.request import ProxyHandler, build_opener

from experiment_archive import choose_folder, delete_runs, export_csvs
from experiment_plan import MODES, compile_plan, native_calibration
from experiment_records import FILES, record_readout
from experiment_currents import current_view, current_csv, write_sample_currents
from experiment_runner import Workbench
from experiment_feedback import REASONS, OPERATIONS, fault_message, failure_detail

PROJECT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).with_name("experiment_web")
DEFAULT_ROOT = PROJECT / "experiment_runs"
STATIC = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css", "/presets.js": "presets.js"}
REF = re.compile(r"\d{2}_[a-z_]+/\d{8}_\d{6}_(?:SIM|USB)_[\w.-]+_[0-9a-f]{8}")


def console_identity(root):
    """Only reuse an instance serving this source revision and data directory."""
    digest = hashlib.sha256()
    digest.update(json.dumps([str(PROJECT.resolve()), str(root.resolve())]).encode())
    files = sorted(WEB.parent.glob("*.py")) + sorted(WEB.glob("*"))
    for path in files:
        if path.is_file():
            digest.update(path.name.encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def run_path(root, ref):
    if not isinstance(ref, str) or not REF.fullmatch(ref):
        raise ValueError("记录编号不合法")
    collection = ref.split("/")[0]
    if collection not in {f"{k}_{v}" for k, v in MODES.items()}:
        raise ValueError("实验目录不存在")
    path = (root / ref).resolve()
    if not path.is_relative_to(root) or not (path / "experiment.json").is_file():
        raise ValueError("记录不存在")
    return path


def list_runs(root):
    items = []
    for mode, name in MODES.items():
        for p in (root / f"{mode}_{name}").glob("*/experiment.json"):
            ref = p.parent.relative_to(root).as_posix()
            try:
                path = run_path(root, ref)
                meta = json.loads(p.read_text(encoding="utf-8"))
                plan = meta["compiled_plan"]
                sample = plan.get("sample_id") or plan["experiment_no"]
                try:
                    summary = json.loads((path / "summary.json").read_text(encoding="utf-8"))
                except (FileNotFoundError, json.JSONDecodeError):
                    summary = {}
                items.append(dict(ref=ref, mode=mode, sample=sample,
                                  batch=plan.get("metadata", {}).get("batch", ""),
                                  time=meta["created_at"], source=meta["source"],
                                  status=summary.get("status", "incomplete"), detail=record_feedback(meta, summary, path), samples=summary.get("samples"),
                                  segments_done=summary.get("segments_done"),
                                  segments_total=summary.get("segments_total", plan.get("segments"))))
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return sorted(items, key=lambda k: (k["time"], k["ref"]), reverse=True)


def record_feedback(meta, summary, path=None):
    detail = summary.get("detail", "")
    if detail not in REASONS:
        return detail
    # Explain older records without rewriting any original experiment files.
    device = meta.get("device", {})
    index = summary.get("segments_done", 0) + 1
    off, operation, event = False, None, None
    if path is not None:
        try:
            with (path / "events.jsonl").open(encoding="utf-8") as stream:
                for line in stream:
                    row = json.loads(line)
                    board = row.get("board", {})
                    if board.get("stage") in OPERATIONS:
                        operation = OPERATIONS[board["stage"]]
                    if row.get("event") == "board_fault":
                        index = row.get("step", index)
                        event = board
                        off = board.get("routes_confirmed") == 1 and board.get("upper_mask") == board.get("lower_mask") == 0
        except (OSError, ValueError, TypeError):
            pass
    action = next((a for a in meta["compiled_plan"]["actions"]
                   if a.get("index") == index), None)
    return failure_detail(fault_message(detail, device, event), action, index, off, operation)


def selected_runs(workbench, refs):
    if not isinstance(refs, list) or not refs or any(not isinstance(ref, str) for ref in refs):
        raise ValueError("请先勾选要处理的实验记录")
    with workbench.lock:
        if workbench.worker is not None and workbench.state["run"] in refs:
            raise ValueError("所选记录中有正在运行的实验，请等它结束")
    paths = []
    for ref in dict.fromkeys(refs):
        path = run_path(workbench.root, ref)
        if path != workbench.root / ref:
            raise PermissionError("不允许通过链接处理实验记录")
        if path not in paths:
            paths.append(path)
    return paths


def open_explorer(path):
    if os.name == "nt":
        from windows_explorer import open_folder
        return open_folder(path)
    subprocess.Popen(["open" if os.uname().sysname == "Darwin" else "xdg-open", str(path)])


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"

    def __init__(self, port, workbench):
        # Capture before accepting requests: subsequent edits on disk must not
        # make an already-running Python process look like the updated one.
        self.identity = console_identity(workbench.root)
        super().__init__(("127.0.0.1", port), Handler)
        self.workbench = workbench
        self.address = f"127.0.0.1:{self.server_port}"
        self.origin = f"http://{self.address}"
        self.file_lock = threading.Lock()
        self.folder_dialog_lock = threading.Lock()

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class Handler(BaseHTTPRequestHandler):
    server: Server

    def log_message(self, *args):
        pass  # Live polling would otherwise overwhelm the terminal.

    def respond(self, code, body, content_type="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def json(self, code, obj):
        self.respond(code, json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8"))

    def download(self, content, name):
        content.seek(0, os.SEEK_END)
        size = content.tell()
        content.seek(0)
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8" if name.endswith(".csv") else "application/octet-stream")
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(name)}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        while size:
            chunk = content.read(min(size, 65536))
            if not chunk:
                break
            self.wfile.write(chunk)
            size -= len(chunk)

    def _route(self):
        if self.headers.get("Host") != self.server.address:
            raise PermissionError("请使用启动器打开的本地网址")
        u = urlsplit(self.path)
        return u.path, {k: vs[0] for k, vs in parse_qs(u.query).items()}

    def _error(self, e):
        code = 403 if isinstance(e, PermissionError) else 400
        try:
            self.json(code, {"error": str(e)})
        except OSError:
            pass

    def do_GET(self):
        try:
            route, q = self._route()
            wb = self.server.workbench
            if route in STATIC:
                p = WEB / STATIC[route]
                self.respond(200, p.read_bytes(), (mimetypes.guess_type(p)[0] or "text/plain") + "; charset=utf-8")
            elif route == "/favicon.ico":
                self.respond(204, b"", "image/x-icon")
            elif route == "/api/identity":
                self.json(200, dict(application="EPX1", identity=self.server.identity))
            elif route == "/api/state":
                self.json(200, wb.state_for(q.get("owner"), int(q.get("since", 0)), int(q.get("generation", 0))))
            elif route == "/api/ports":
                from serial.tools.list_ports import comports
                self.json(200, [{"port": p.device, "description": p.description} for p in sorted(comports())])
            elif route == "/api/runs":
                self.json(200, list_runs(wb.root))
            elif route == "/api/run":
                path = run_path(wb.root, q.get("ref"))
                summary = path / "summary.json"
                try:
                    data = json.loads(summary.read_text(encoding="utf-8")) if summary.is_file() else None
                except json.JSONDecodeError:
                    data = None  # The worker may be finishing this run.
                steps = []
                summary_has_special_view = data and data.get("analysis")
                if data and not summary_has_special_view and (path / "steps.csv").is_file():
                    with (path / "steps.csv").open(encoding="utf-8-sig", newline="") as f:
                        steps = list(islice(csv.DictReader(f), 16))
                current = current_view(path) if data else None
                files = sorted(f.name for f in path.iterdir() if f.name in FILES)
                if current:
                    files.insert(0, "current.csv")
                if "samples.csv" in files:
                    files.insert(files.index("samples.csv") + 1, "samples_original.csv")
                meta = json.loads((path / "experiment.json").read_text(encoding="utf-8"))
                self.json(200, dict(path=str(path), files=files, summary=data, steps=steps, current=current,
                                    feedback=record_feedback(meta, data, path) if data else ""))
            elif route == "/api/file":
                path = run_path(wb.root, q.get("ref"))
                file = q.get("name")
                if file == "samples.csv":
                    if not (path / "summary.json").is_file():
                        raise ValueError("请等本轮结束后下载带mA的采样明细")
                    with tempfile.SpooledTemporaryFile(max_size=1024 * 1024) as content:
                        write_sample_currents(path, content)
                        self.download(content, "samples.csv")
                    return
                if file == "current.csv":
                    view = current_view(path)
                    if view is None:
                        raise ValueError("本轮尚未生成电流结果")
                    self.respond(200, current_csv(view), "text/csv; charset=utf-8",
                                 {"Content-Disposition": "attachment; filename=current.csv"})
                    return
                if file not in FILES and file != "samples_original.csv":
                    raise ValueError("未知文件")
                target = (path / ("samples.csv" if file == "samples_original.csv" else file)).resolve()
                if not target.is_relative_to(path):
                    raise PermissionError("文件不在记录目录中")
                with target.open("rb") as f:
                    self.download(f, file)
            else:
                self.json(404, {"error": "页面不存在"})
        except (ValueError, OSError, AttributeError, TypeError, ImportError) as e:
            self._error(e)

    def do_POST(self):
        try:
            route, _ = self._route()
            if self.headers.get("Origin") != self.server.origin or self.headers.get("X-PNN-Console") != "1":
                raise PermissionError("只接受工作台页面发出的操作")
            if self.headers.get_content_type() != "application/json":
                raise ValueError("需要 JSON 请求")
            length = int(self.headers.get("Content-Length", "0"))
            max_body = 4 * 1024 * 1024 if route in ("/api/records/export-csv", "/api/records/delete") else 131072
            if not 0 < length <= max_body:
                raise ValueError("请求大小超出限制")
            d = json.loads(self.rfile.read(length))
            if not isinstance(d, dict):
                raise ValueError("请求必须是对象")
            wb = self.server.workbench
            result = {"ok": True}
            if route == "/api/connect":
                result = wb.connect(d.get("source"), d.get("port"))
            elif route == "/api/refresh":
                result = wb.refresh_device()
            elif route == "/api/device-settings":
                result = wb.configure_device(d.get("sample_interval_us"), d.get("current_limit_ma"))
            elif route == "/api/disconnect":
                wb.disconnect()
            elif route == "/api/validate":
                result = compile_plan(d)
            elif route == "/api/start":
                result["ref"] = wb.start(d["configuration"], d.get("owner"), d.get("confirmed"))
            elif route == "/api/stop":
                wb.stop()
            elif route == "/api/continue":
                wb.resume(d.get("owner"), d)
            elif route == "/api/open-folder":
                ref = d.get("ref")
                path = run_path(wb.root, ref) if ref is not None else wb.root
                path.mkdir(parents=True, exist_ok=True)
                result["path"] = str(path)
                try:
                    result["shown"] = open_explorer(path)
                except OSError as exc:
                    result["open_error"] = str(exc)
            elif route == "/api/records/export-csv":
                refs = d.get("refs")
                selected_runs(wb, refs)
                if "folder" in d:
                    folder = d["folder"]
                    if not isinstance(folder, str) or not Path(folder).is_absolute():
                        raise ValueError("请输入目标文件夹的完整路径")
                    destination = Path(folder).resolve()
                    if not destination.is_dir():
                        raise ValueError("目标文件夹不存在")
                else:
                    if not self.server.folder_dialog_lock.acquire(blocking=False):
                        raise ValueError("请先完成当前的文件夹选择")
                    try:
                        destination = choose_folder(wb.root.parent)
                    finally:
                        self.server.folder_dialog_lock.release()
                if destination is None:
                    result["cancelled"] = True
                else:
                    with self.server.file_lock:
                        result.update(export_csvs(selected_runs(wb, refs), destination))
            elif route == "/api/records/delete":
                if d.get("confirmed") is not True:
                    raise ValueError("请先确认永久删除所选实验")
                with self.server.file_lock:
                    result.update(delete_runs(wb.root, selected_runs(wb, d.get("refs"))))
                    wb.forget_removed_runs(result["removed"])
            elif route == "/api/readout":
                with self.server.file_lock:
                    path = run_path(wb.root, d.get("ref"))
                    if not (path / "summary.json").is_file():
                        raise ValueError("请在实验结束后添加独立读数")
                    if "_SIM_" in path.name:
                        raise ValueError("模拟记录不接收实测读数")
                    record_readout(path, d)
            else:
                self.json(404, {"error": "接口不存在"})
                return
            self.json(200, result)
        except (ValueError, OSError, AttributeError, TypeError, KeyError, ImportError) as e:
            self._error(e)


def console_is_running(url, expected_identity):
    opener = build_opener(ProxyHandler({}))
    try:
        address = url + "api/identity"
        with opener.open(address, timeout=1) as response:
            data = json.loads(response.read(4096))
            return (response.geturl() == address and isinstance(data, dict)
                    and data.get("application") == "EPX1" and data.get("identity") == expected_identity)
    except (OSError, ValueError):
        return False


def open_console(url):
    if webbrowser.open(url):
        return True
    print(f"无法自动打开浏览器。请在浏览器地址栏输入 {url}", flush=True)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--out", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    url = f"http://127.0.0.1:{args.port}/"
    can_reopen = (
        args.port != 0 and not args.no_browser and args.calibration is None
        and args.out.resolve() == DEFAULT_ROOT.resolve()
    )
    identity = console_identity(args.out)
    if can_reopen and console_is_running(url, identity):
        return 0 if open_console(url) else 1
    calibration = native_calibration(json.loads(args.calibration.read_text(encoding="utf-8-sig"))) if args.calibration else None
    wb = Workbench(args.out, calibration)
    try:
        server = Server(args.port, wb)
    except OSError as exc:
        # Another launch may have bound the port since the first request.
        if can_reopen and console_is_running(url, identity):
            return 0 if open_console(url) else 1
        parser.exit(1, f"工作台无法在 {url} 启动：{exc}。若有旧版工作台，请先关闭它的服务窗口再重试。\n")
    with server:
        print(f"物理神经网络 · 四实验工作台：{server.origin}/", flush=True)
        print(f"数据位置：{wb.root}（退出控制台：Ctrl+C）", flush=True)
        if not args.no_browser:
            open_console(server.origin + "/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            wb.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
