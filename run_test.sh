#!/usr/bin/env bash
set -euo pipefail
python run_checks.py input_backup.py --expect=vulnerable
python run_checks.py input.py --expect=secure
echo "All checks completed successfully."