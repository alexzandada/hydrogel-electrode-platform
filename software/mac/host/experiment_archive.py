"""Bulk archive operations for records resolved and checked by the workbench."""
from __future__ import annotations

from pathlib import Path
import io
import shutil
import subprocess
import sys
import tempfile

from experiment_currents import current_csv, current_view, write_sample_currents


def choose_folder(initial: Path) -> Path | None:
    if sys.platform == "darwin":
        # A command-line Python installation need not include Tk. Pass the path
        # as argv rather than interpolating it into AppleScript source.
        script = '''on run argv
try
return POSIX path of (choose folder with prompt "选择 CSV 导出文件夹" default location (POSIX file (item 1 of argv)))
on error number -128
return ""
end try
end run'''
        result = subprocess.run(["osascript", "-e", script, str(initial)],
                                capture_output=True, text=True)
        if result.returncode:
            raise OSError("无法打开本机文件夹选择窗口：" + result.stderr.strip())
        path = result.stdout.rstrip("\r\n")
        return Path(path).resolve() if path else None
    import tkinter as tk
    from tkinter import filedialog

    try:
        parent = tk.Tk()
        try:
            parent.title("批量导出 CSV")
            parent.resizable(False, False)
            tk.Label(parent, text="请选择导出文件夹", padx=20, pady=12).pack()
            parent.attributes("-topmost", True)
            parent.update_idletasks()
            parent.eval("tk::PlaceWindow . center")
            parent.update()
            path = filedialog.askdirectory(parent=parent, title="选择 CSV 导出文件夹",
                                           initialdir=initial, mustexist=True)
        finally:
            parent.destroy()
    except tk.TclError as exc:
        raise OSError("无法打开本机文件夹选择窗口") from exc
    return Path(path).resolve() if path else None


def export_csvs(runs: list[Path], destination: Path) -> dict:
    if any(destination.is_relative_to(run) for run in runs):
        raise ValueError("请选择实验记录目录之外的位置")
    created, skipped, failed = [], [], []
    for run in runs:
        found = False
        for folder, subdirs, files in run.walk():
            subdirs[:] = sorted(name for name in subdirs
                                if not (folder / name).is_symlink() and not (folder / name).is_junction())
            for name in sorted(files):
                source = folder / name
                if source.suffix.lower() != ".csv" or source.is_symlink() or not source.is_file():
                    continue
                found = True
                relative = "__".join(source.relative_to(run).with_suffix("").parts)
                stem = f"{run.parent.name}__{run.name}__{relative}"
                try:
                    if source == run / "samples.csv":
                        with tempfile.SpooledTemporaryFile(max_size=1024 * 1024) as content:
                            write_sample_currents(run, content)
                            content.seek(0)
                            created.append(_write_csv(content, destination, stem))
                        created.append(_copy_csv(source, destination, stem + "_original"))
                    else:
                        created.append(_copy_csv(source, destination, stem))
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    failed.append({"file": source.relative_to(run.parent.parent).as_posix(), "error": str(exc)})
        # The mA download is a derived view, so it does not exist among the raw
        # acquisition files. Include the same result in a bulk export.
        try:
            view = current_view(run)
            if view is not None:
                found = True
                stem = f"{run.parent.name}__{run.name}__current"
                created.append(_write_csv(io.BytesIO(current_csv(view)), destination, stem))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            failed.append({"file": f"{run.parent.name}/{run.name}/current.csv", "error": str(exc)})
        if not found:
            skipped.append(run.name)
    return {"path": str(destination), "files": created, "skipped": skipped, "failed": failed}


def _copy_csv(source: Path, destination: Path, stem: str) -> str:
    with source.open("rb") as content:
        return _write_csv(content, destination, stem)


def _write_csv(content, destination: Path, stem: str) -> str:
    number = 1
    while True:
        suffix = "" if number == 1 else f"__{number}"
        target = destination / f"{stem}{suffix}.csv"
        try:
            output = target.open("xb")
        except FileExistsError:
            number += 1
            continue
        try:
            with output:
                shutil.copyfileobj(content, output)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return target.name


def delete_runs(root: Path, runs: list[Path]) -> dict:
    deleted, failed, removed = [], [], []
    # Stage a run on the same volume before recursively deleting it. The archive
    # can never expose a partly removed run as a valid record.
    pending = Path(tempfile.mkdtemp(prefix=".pending-delete-", dir=root)).resolve()
    if pending.parent != root:
        raise PermissionError("删除暂存目录不在实验目录内")
    try:
        for count, path in enumerate(runs, 1):
            ref = path.relative_to(root).as_posix()
            target = pending / f"{count}__{path.name}"
            try:
                path.rename(target)
            except OSError as exc:
                failed.append({"ref": ref, "path": str(path), "error": str(exc)})
                continue
            removed.append(ref)
            try:
                if target.resolve().parent != pending:
                    raise PermissionError("暂存记录指向实验目录之外")
                shutil.rmtree(target)
            except OSError as exc:
                failed.append({"ref": ref, "path": str(target), "error": str(exc)})
            else:
                deleted.append(ref)
    finally:
        try:
            pending.rmdir()
        except OSError:
            pass  # Report files kept here when removal could not finish.
    return {"deleted": deleted, "removed": removed, "failed": failed}
