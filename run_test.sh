#!/usr/bin/env bash
set -euo pipefail
echo "Running pytest..."
if ! command -v pytest >/dev/null 2>&1; then
	echo "pytest not available, falling back to run_local_tests.py"
	if [ "$#" -gt 0 ]; then
		python run_local_tests.py "$1"
	else
		python run_local_tests.py
	fi
	status=$?
	exit $status
fi

if [ "$#" -gt 0 ]; then
	TARGET="$1"
	echo "Running tests for: $TARGET"
	pytest -q "$TARGET"
else
	pytest -q
fi
status=$?
echo "pytest exit status: $status"
exit $status
