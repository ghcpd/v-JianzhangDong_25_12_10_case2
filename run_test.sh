#!/usr/bin/env bash
set -e
MODULE=${1:-input}
export TARGET_MODULE="$MODULE"
pytest -q tests || exit $?
