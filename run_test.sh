#!/usr/bin/env bash
set -e
# Ensure we run tests with predictable environment
export PAYMENT_TOKEN=test_payment_token
export INTERNAL_AUTH=test_internal_auth
export API_KEY=test_api_key
export DB_FILE=appdata.db

mkdir -p logs
python3 -u tests/test_security.py | tee logs/test_run.log
EXIT=${PIPESTATUS[0]}
if [ $EXIT -eq 0 ]; then
  echo "$(date -Is) TEST PASSED" | tee -a logs/test_run.log
  exit 0
else
  echo "$(date -Is) TEST FAILED" | tee -a logs/test_run.log
  exit $EXIT
fi
