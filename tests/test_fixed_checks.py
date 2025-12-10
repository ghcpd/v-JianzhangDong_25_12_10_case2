import re
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXED = (ROOT / "input.py").read_text(encoding="utf-8")


def test_no_hardcoded_payment_token():
    assert not re.search(r"PAYMENT_TOKEN\s*=\s*\".+\"", FIXED)


def test_uses_hmac_instead_of_md5():
    assert "hashlib.md5" not in FIXED
    assert "hmac.new" in FIXED


def test_sql_is_parameterized():
    assert "WHERE id = ?" in FIXED


def test_export_does_not_use_shell():
    assert "subprocess.Popen" not in FIXED
    assert "zipfile.ZipFile" in FIXED


def test_debug_not_enabled_by_default():
    assert "app.run(debug=True)" not in FIXED


def test_update_records_restricts_path():
    assert "CONFIG_DIR" in FIXED and "os.path.abspath" in FIXED
