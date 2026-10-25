# -*- coding: utf-8 -*-
"""
CSV 数据处理统一入口。

本脚本整合了 ``data_main.py`` 中的全部处理流程：

1. 合并指定目录中的 CSV 文件；
2. 对合并结果进行平滑、首尾截断和按行保留最大值处理；
3. 将合并 CSV 和平滑 CSV 转换为可交互的 HTML 折线图；
4. 可选地把生成的 CSV、HTML 文件归集到输出目录的时间戳子目录中。

脚本会导入并复用以下现有模块：

- ``total_csv_generate.py``：合并 CSV；
- ``data_smooth_and_truncated.py``：平滑和截断数据；
- ``csv_to_html_plotter.py``：生成 HTML 图表；
- ``move_csv_files.py``：保留模块兼容性。该模块原函数固定处理脚本目录，
  因此本脚本实现了支持任意输出目录的等价归集函数。

默认行为：

- 输入目录和输出目录均为本脚本所在目录；
- ``merge、smooth、html、move`` 四个阶段全部执行；
- 原始 CSV 默认保留。只有显式指定 ``--delete-source`` 才会在合并成功后删除；
- 合并文件名为 ``merged.csv``；
- 平滑文件名为 ``merged_smooth_and_truncated.csv``；
- move 阶段会把本次生成的 CSV 和 HTML 移到输出目录中的时间戳子目录。

常用命令：

1. 指定待合并目录和结果目录，执行全部阶段：

   python dataprocess.py --input-dir "待合并目录" --output-dir "结果目录"

2. 只执行合并、平滑和 HTML 生成，不归集到时间戳子目录：

    python dataprocess.py --input-dir "C:/Users/86134/Desktop/物理神经网络/code/1newcode" --output-dir "C:/Users/86134/Desktop/物理神经网络/code/1newcode" `
        --steps merge html move  --merged-name "5sample_2duty50%·.csv" 

3. 自定义输出文件名：

   python dataprocess.py --merged-name "total.csv" `
       --smooth-name "total_smooth.csv"

4. 合并成功后删除参与合并的原始 CSV（请谨慎使用）：

   python dataprocess.py --input-dir "待合并目录" --delete-source

依赖库：pandas、numpy、tqdm、plotly。
"""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

# 直接复用原脚本中已经实现并验证过的数据处理功能。
from csv_to_html_plotter import create_html_plot
from data_smooth_and_truncated import data_smooth_and_truncated
from total_csv_generate import merge_csv_files

# 导入移动模块，以保持与 data_main.py 相同的模块组成。
# 原模块的 move_csv_all_files_to_parent() 固定使用 move_csv_files.py 所在目录，
# 无法接受本脚本的 --output-dir，因此实际移动由 archive_generated_files() 完成。
import move_csv_files  # noqa: F401


# 脚本所在目录同时也是未提供命令行目录参数时的默认目录。
SCRIPT_DIR = Path(__file__).resolve().parent

# 支持的四个处理阶段及其固定执行顺序。
ALL_STEPS = ("merge", "smooth", "html", "move")

# HTML 阶段只处理本次流程生成的两个 CSV，避免误处理输出目录中的历史数据。
CSV_SUFFIX = ".csv"


def normalize_csv_name(name: str, option_name: str) -> str:
    """
    检查并规范用户指定的 CSV 输出文件名。

    Args:
        name: 命令行传入的文件名，例如 ``merged.csv``。
        option_name: 对应参数名，仅用于生成清晰的错误信息。

    Returns:
        规范后的纯文件名。如果用户没有写 ``.csv``，会自动补上扩展名。

    Raises:
        ValueError: 传入内容包含目录，或文件名为空。

    输出目录由 ``--output-dir`` 单独控制，所以这里不允许在文件名中夹带路径，
    可避免同一个参数同时表达两个不同含义。
    """
    raw_name = name.strip()
    if not raw_name:
        raise ValueError(f"{option_name} 不能为空。")

    path = Path(raw_name)
    if path.name != raw_name:
        raise ValueError(
            f"{option_name} 只能是文件名，不能包含目录：{name!r}。"
            "请使用 --output-dir 指定输出目录。"
        )

    if path.suffix.lower() != CSV_SUFFIX:
        path = path.with_suffix(CSV_SUFFIX)
    return path.name


def discover_source_csv_files(
    input_dir: Path,
    excluded_paths: Iterable[Path],
    sort_by: str,
    ascending: bool,
) -> list[Path]:
    """
    查找本次需要参与合并的 CSV 文件。

    Args:
        input_dir: 待扫描的输入目录，只扫描当前层，不递归进入子目录。
        excluded_paths: 必须排除的文件路径，通常是本次合并和平滑输出文件。
        sort_by: ``name`` 按名称排序，``mtime`` 按修改时间排序，
            ``none`` 保持目录扫描顺序。
        ascending: 是否升序排列。

    Returns:
        已排除输出文件并按指定方式排序的 CSV 路径列表。

    这个预扫描步骤很重要：当输入目录和输出目录相同时，旧的 ``merged.csv``
    可能已经存在。如果不排除它，新一轮运行会把上次合并结果再次作为源文件，
    从而造成数据重复。
    """
    excluded = {path.resolve() for path in excluded_paths}
    files = [
        path.resolve()
        for path in input_dir.glob("*.csv")
        if path.resolve() not in excluded
    ]

    if sort_by == "name":
        files.sort(key=lambda path: path.name, reverse=not ascending)
    elif sort_by == "mtime":
        files.sort(key=lambda path: path.stat().st_mtime, reverse=not ascending)

    return files


def merge_selected_csv_files(
    source_files: Sequence[Path],
    output_file: Path,
    sort_by: str,
    ascending: bool,
    parse_dates_first_col: bool,
    delete_source: bool,
) -> Path:
    """
    使用 ``total_csv_generate.merge_csv_files`` 合并预先筛选的源文件。

    原合并函数接收目录而不是文件列表。为了既复用原函数，又确保只合并经过
    筛选的 CSV，本函数创建一个临时工作目录，并在其中为源文件建立硬链接；
    如果文件系统不支持硬链接，则退回为普通复制。随后调用原函数完成合并。

    Args:
        source_files: 已筛选并排序的源 CSV 文件列表。
        output_file: 合并结果路径。
        sort_by: 传给原合并函数的排序方式。
        ascending: 是否升序合并。
        parse_dates_first_col: 是否把每个 CSV 的第一列解析为日期。
        delete_source: 合并成功后是否删除真实源文件。

    Returns:
        合并结果的完整路径。

    Raises:
        RuntimeError: 原合并函数没有成功生成输出文件。

    临时目录只包含本次选中的文件，因此不会把输出目录中的历史合并文件误纳入。
    ``delete_source`` 不传给原函数，因为原函数看到的是临时链接或副本；只有
    合并成功后，才由本函数删除真实源文件。
    """
    temp_dir = output_file.parent / f".dataprocess_merge_{datetime.now():%Y%m%d_%H%M%S_%f}"
    temp_dir.mkdir(parents=True, exist_ok=False)

    try:
        for sequence, source_file in enumerate(source_files):
            # 编号前缀固定合并顺序；即使不同文件名在临时目录中排序也不会错位。
            linked_file = temp_dir / f"{sequence:08d}_{source_file.name}"
            try:
                linked_file.hardlink_to(source_file)
            except OSError:
                shutil.copy2(source_file, linked_file)

        # 临时文件名已经带有顺序编号，所以这里始终按名称升序调用原合并函数。
        result = merge_csv_files(
            directory_path=temp_dir,
            output_file=str(output_file),
            sort_by="name",
            ascending=True,
            parse_dates_first_col=parse_dates_first_col,
            delete_source=False,
        )

        if result is None or not output_file.is_file():
            raise RuntimeError("CSV 合并失败，未生成预期的输出文件。")

        # 删除源文件是不可逆操作，只在合并结果确认存在后执行。
        if delete_source:
            deleted_count = 0
            for source_file in source_files:
                try:
                    source_file.unlink()
                    print(f"已删除源文件: {source_file}")
                    deleted_count += 1
                except OSError as exc:
                    print(f"警告：删除源文件失败，将继续处理: {source_file}，原因: {exc}")
            print(f"共删除 {deleted_count} 个真实源 CSV 文件。")

        return output_file
    finally:
        # 临时目录只包含本脚本创建的链接或副本，流程结束后无论成功失败都清理。
        shutil.rmtree(temp_dir, ignore_errors=True)


def archive_generated_files(
    files: Iterable[Path],
    output_dir: Path,
    folder_name: str,
) -> tuple[Path, list[Path]]:
    """
    把本次生成的 CSV 和 HTML 文件移动到输出目录的时间戳子目录。

    Args:
        files: 本次流程实际生成、且需要归集的文件路径。
        output_dir: 用户通过 ``--output-dir`` 指定的结果目录。
        folder_name: 时间戳子目录的名称前缀，默认是 ``data``。

    Returns:
        二元组 ``(归集目录, 移动后的文件路径列表)``。

    与 ``move_csv_files.move_csv_all_files_to_parent`` 相比，本函数不会依赖模块
    自身位置，也不会移动输出目录中的无关历史文件。这样才能满足“合并 CSV 与
    HTML 都位于用户指定目录”的要求：归集子目录仍位于该输出目录内部。
    """
    timestamp = datetime.now().strftime("%Y年%m月%d日_%H%M%S")
    archive_dir = output_dir / f"{folder_name}_{timestamp}"

    # 极少数情况下，一秒内重复启动可能产生命名冲突，此时追加递增编号。
    if archive_dir.exists():
        sequence = 1
        while (output_dir / f"{folder_name}_{timestamp}_{sequence}").exists():
            sequence += 1
        archive_dir = output_dir / f"{folder_name}_{timestamp}_{sequence}"

    archive_dir.mkdir(parents=True, exist_ok=False)
    moved_files: list[Path] = []

    # 使用 resolve() 去重，防止同一路径被重复加入列表后执行两次移动。
    unique_files = list(dict.fromkeys(path.resolve() for path in files))
    for source_file in unique_files:
        if not source_file.is_file():
            print(f"警告：待归集文件不存在，已跳过: {source_file}")
            continue

        target_file = archive_dir / source_file.name
        if target_file.exists():
            target_file = archive_dir / (
                f"{source_file.stem}_{datetime.now():%Y%m%d_%H%M%S_%f}"
                f"{source_file.suffix}"
            )

        shutil.move(str(source_file), str(target_file))
        moved_files.append(target_file)
        print(f"已移动: {source_file.name} -> {archive_dir}")

    return archive_dir, moved_files


def parse_args() -> argparse.Namespace:
    """定义并解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description=(
            "合并 CSV，执行平滑截断，生成 HTML 图表，并可将结果归集到时间戳目录。"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=SCRIPT_DIR,
        help="待合并 CSV 所在目录；默认是 dataprocess.py 所在目录。",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=SCRIPT_DIR,
        help="合并 CSV、平滑 CSV 和 HTML 的输出目录；默认是脚本目录。",
    )
    parser.add_argument(
        "--merged-name",
        default="merged.csv",
        help="合并后 CSV 的文件名；默认 merged.csv。",
    )
    parser.add_argument(
        "--smooth-name",
        default="merged_smooth_and_truncated.csv",
        help="平滑截断后 CSV 的文件名；默认 merged_smooth_and_truncated.csv。",
    )
    parser.add_argument(
        "--steps",
        nargs="+",
        choices=ALL_STEPS,
        default=list(ALL_STEPS),
        metavar="STEP",
        help=(
            "选择要执行的阶段，可选 merge smooth html move。\n"
            "可以指定一个或多个；省略时按顺序执行全部阶段。"
        ),
    )
    parser.add_argument(
        "--sort-by",
        choices=("name", "mtime", "none"),
        default="name",
        help="源 CSV 排序方式：文件名、修改时间或不排序；默认 name。",
    )
    parser.add_argument(
        "--descending",
        action="store_true",
        help="按名称或修改时间降序合并；默认升序。",
    )
    parser.add_argument(
        "--parse-dates-first-col",
        action="store_true",
        help="读取源 CSV 时把第一列解析为日期。",
    )
    parser.add_argument(
        "--delete-source",
        action="store_true",
        help="合并成功后删除参与合并的原始 CSV；默认保留，请谨慎使用。",
    )
    parser.add_argument(
        "--archive-name",
        default="data",
        help="move 阶段创建的时间戳子目录前缀；默认 data。",
    )

    return parser.parse_args()


def validate_step_dependencies(steps: set[str], merged_file: Path, smooth_file: Path) -> None:
    """
    在执行前检查被跳过阶段所需的输入文件是否已经存在。

    例如只执行 ``smooth`` 时，不会先运行 ``merge``，因此合并文件必须已经位于
    ``--output-dir`` 中；只执行 ``html`` 时，至少要存在一个预期 CSV 文件。
    """
    if "smooth" in steps and "merge" not in steps and not merged_file.is_file():
        raise FileNotFoundError(
            f"未执行 merge 阶段，但平滑处理所需文件不存在: {merged_file}"
        )

    if "html" in steps and "merge" not in steps and "smooth" not in steps:
        if not merged_file.is_file() and not smooth_file.is_file():
            raise FileNotFoundError(
                "未执行 merge/smooth 阶段，且输出目录中不存在可转换的预期 CSV："
                f"{merged_file.name} 或 {smooth_file.name}"
            )


def main() -> None:
    """按照固定顺序执行用户选择的数据处理阶段。"""
    args = parse_args()

    input_dir = args.input_dir.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()

    if not input_dir.is_dir():
        raise NotADirectoryError(f"输入目录不存在或不是目录: {input_dir}")

    # 输出目录允许尚未存在，脚本会自动创建完整目录层级。
    output_dir.mkdir(parents=True, exist_ok=True)

    merged_name = normalize_csv_name(args.merged_name, "--merged-name")
    smooth_name = normalize_csv_name(args.smooth_name, "--smooth-name")
    if merged_name.casefold() == smooth_name.casefold():
        raise ValueError("--merged-name 与 --smooth-name 不能使用相同文件名。")

    merged_file = output_dir / merged_name
    smooth_file = output_dir / smooth_name
    selected_steps = set(args.steps)
    validate_step_dependencies(selected_steps, merged_file, smooth_file)

    print("=" * 72)
    print("CSV 数据处理流程")
    print(f"输入目录: {input_dir}")
    print(f"输出目录: {output_dir}")
    print(f"执行阶段: {', '.join(step for step in ALL_STEPS if step in selected_steps)}")
    print("=" * 72)

    # generated_files 只记录本次运行实际生成或确认参与后续阶段的结果文件。
    generated_files: list[Path] = []

    # 阶段 1：合并输入目录中的所有有效源 CSV。
    if "merge" in selected_steps:
        print("\n[1/4] 开始合并 CSV 文件……")
        source_files = discover_source_csv_files(
            input_dir=input_dir,
            excluded_paths=(merged_file, smooth_file),
            sort_by=args.sort_by,
            ascending=not args.descending,
        )
        if not source_files:
            raise FileNotFoundError(f"输入目录中没有可合并的 CSV 文件: {input_dir}")

        print(f"共找到 {len(source_files)} 个源 CSV 文件：")
        for source_file in source_files:
            print(f"  - {source_file.name}")

        merge_selected_csv_files(
            source_files=source_files,
            output_file=merged_file,
            sort_by=args.sort_by,
            ascending=not args.descending,
            parse_dates_first_col=args.parse_dates_first_col,
            delete_source=args.delete_source,
        )
        generated_files.append(merged_file)
        print(f"合并完成: {merged_file}")
    elif merged_file.is_file():
        # 后续阶段可能使用已有合并文件，因此把它加入本次结果集合。
        generated_files.append(merged_file)

    # 阶段 2：调用原模块执行平滑、截断、保留行最大值和中值替换。
    if "smooth" in selected_steps:
        print("\n[2/4] 开始平滑和截断数据……")
        result = data_smooth_and_truncated(str(merged_file), str(smooth_file))
        if result is None or not smooth_file.is_file():
            raise RuntimeError("平滑和截断处理失败，未生成预期输出文件。")
        generated_files.append(smooth_file)
        print(f"平滑和截断完成: {smooth_file}")
    elif smooth_file.is_file():
        generated_files.append(smooth_file)

    # 阶段 3：只为合并结果和平滑结果生成 HTML，且 HTML 与 CSV 位于同一目录。
    if "html" in selected_steps:
        print("\n[3/4] 开始生成 HTML 可视化文件……")
        html_sources = [
            path
            for path in (merged_file, smooth_file)
            if path.is_file()
        ]
        if not html_sources:
            raise FileNotFoundError("没有可用于生成 HTML 的 CSV 文件。")

        for csv_file in html_sources:
            html_result = create_html_plot(str(csv_file))
            if html_result is None:
                raise RuntimeError(f"HTML 生成失败: {csv_file}")
            html_file = Path(html_result).resolve()
            generated_files.append(html_file)
            print(f"HTML 生成完成: {html_file}")

    # 阶段 4：把本次结果移动到 output_dir 内的时间戳子目录。
    if "move" in selected_steps:
        print("\n[4/4] 开始归集本次生成的 CSV 和 HTML 文件……")
        archive_candidates = [
            path
            for path in generated_files
            if path.suffix.lower() in {".csv", ".html"} and path.is_file()
        ]
        if not archive_candidates:
            raise FileNotFoundError("没有可归集的 CSV 或 HTML 文件。")

        archive_dir, moved_files = archive_generated_files(
            files=archive_candidates,
            output_dir=output_dir,
            folder_name=args.archive_name,
        )
        generated_files = moved_files
        print(f"文件归集完成: {archive_dir}")

    print("\n" + "=" * 72)
    print("所有选定操作均已完成。最终结果：")
    for result_file in dict.fromkeys(generated_files):
        print(f"  - {result_file}")
    print("=" * 72)


if __name__ == "__main__":
    # 直接运行 dataprocess.py 时执行主流程；被其他脚本导入时不会自动处理数据。
    main()
