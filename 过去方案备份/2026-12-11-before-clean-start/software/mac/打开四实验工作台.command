#!/bin/zsh
set -e
source "${0:A:h}/scripts/python-env.sh"
cd -- "$MAC_ROOT"
exec "$MAC_PYTHON" host/experiment_server.py --port 8766 "$@"
