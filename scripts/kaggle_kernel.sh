#!/usr/bin/env bash
# Explicit, user-operated Kaggle CLI bridge. Credentials never pass through Bugython.
set -euo pipefail
usage() {
  echo "Usage: scripts/kaggle_kernel.sh push PACKAGE_DIR | status USERNAME/SLUG | output USERNAME/SLUG OUTPUT_DIR" >&2
  exit 2
}
[[ $# -ge 2 ]] || usage
action="$1"; shift
command -v kaggle >/dev/null 2>&1 || { echo "Install Kaggle CLI first: python -m pip install kaggle" >&2; exit 2; }
case "$action" in
  push)
    [[ $# -eq 1 ]] || usage
    dir="$(cd "$1" && pwd)"
    meta="$dir/kernel-metadata.json"
    [[ -f "$meta" && -f "$dir/notebook.ipynb" ]] || { echo "Expected kernel-metadata.json and notebook.ipynb in package directory" >&2; exit 2; }
    id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$meta")"
    [[ "$id" != *YOUR_KAGGLE_USERNAME* && "$id" == */* ]] || { echo "Edit kernel-metadata.json id to USERNAME/SLUG before push" >&2; exit 2; }
    if [[ ! -f "$HOME/.kaggle/kaggle.json" && -z "${KAGGLE_USERNAME:-}" && -z "${KAGGLE_KEY:-}" ]]; then
      echo "Configure your own Kaggle API token locally in ~/.kaggle/kaggle.json or KAGGLE_USERNAME/KAGGLE_KEY." >&2
      exit 2
    fi
    if [[ -f "$HOME/.kaggle/kaggle.json" ]]; then chmod 600 "$HOME/.kaggle/kaggle.json"; fi
    (cd "$dir" && kaggle kernels push -p .)
    ;;
  status)
    [[ $# -eq 1 && "$1" == */* ]] || usage
    kaggle kernels status "$1"
    ;;
  output)
    [[ $# -eq 2 && "$1" == */* ]] || usage
    mkdir -p "$2"
    kaggle kernels output "$1" -p "$2"
    ;;
  *) usage ;;
esac
