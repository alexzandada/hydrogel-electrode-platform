#!/bin/zsh
# Source this file from an entry point; it sets MAC_ROOT and MAC_PYTHON.
set -e
MAC_ROOT="${${(%):-%N}:A:h:h}"
MAC_PYTHON="$MAC_ROOT/.venv/bin/python"
if ! "$MAC_PYTHON" -c 'import sys; assert sys.version_info >= (3, 12)' 2>/dev/null; then
  selected=""
  uv_python=""
  if command -v uv >/dev/null 2>&1; then
    uv_python="$(uv python find --offline '>=3.12' 2>/dev/null || true)"
  fi
  for candidate in "${PNN_PYTHON:-}" python3.14 python3.13 python3.12 python3 "$uv_python"; do
    if [[ -n "$candidate" ]] && command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; assert sys.version_info >= (3, 12)' 2>/dev/null; then
      selected="$candidate"
      break
    fi
  done
  if [[ -z "$selected" ]]; then
    print -u2 '需要 Python 3.12 或更新版本。安装后重试，或设置 PNN_PYTHON 为其可执行文件路径。'
    return 1
  fi
  "$selected" -m venv "$MAC_ROOT/.venv"
fi
if ! "$MAC_PYTHON" -c 'import serial; assert serial.VERSION == "3.5"' 2>/dev/null; then
  "$MAC_PYTHON" -m pip install -r "$MAC_ROOT/host/requirements.txt"
fi
export PYTHONUTF8=1
