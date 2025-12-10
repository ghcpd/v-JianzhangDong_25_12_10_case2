import re
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKUP = (ROOT / "input_backup.py").read_text(encoding="utf-8")


def test_contains_hardcoded_secrets():
    assert re.search(r"PAYMENT_TOKEN\s*=\s*\".+\"", BACKUP), "PAYMENT_TOKEN should be hardcoded in backup"


def test_uses_md5_for_auth():
    assert "hashlib.md5" in BACKUP


def test_sql_uses_string_interpolation():
    assert "%s" in BACKUP and "SELECT" in BACKUP


def test_export_uses_shell_subprocess():
    assert "subprocess.Popen" in BACKUP and "shell=True" in BACKUP


def test_debug_mode_enabled():
    assert "app.run(debug=True)" in BACKUP


def test_update_records_reads_arbitrary_path():
    assert "with open(path)" in BACKUP
