import os
import sqlite3
import importlib
import sys
from unittest import mock

TARGET_MODULE = os.environ.get('TARGET_MODULE', 'input')

# Ensure current directory is in import path
sys.path.insert(0, os.getcwd())

module = importlib.import_module(TARGET_MODULE)


def setup_test_db(dbfile='appdata.db'):
    if os.path.exists(dbfile):
        os.remove(dbfile)
    conn = sqlite3.connect(dbfile)
    c = conn.cursor()
    c.execute('CREATE TABLE profiles (id TEXT PRIMARY KEY, name TEXT, balance INTEGER)')
    c.execute("INSERT INTO profiles (id,name,balance) VALUES ('1','Alice',100)")
    c.execute("INSERT INTO profiles (id,name,balance) VALUES ('2','Bob',200)")
    conn.commit()
    conn.close()


def test_sql_injection_behavior():
    setup_test_db()
    # Attempt injection
    inj = "1' OR '1'='1"
    result = module.query_profile(inj)
    if TARGET_MODULE == 'input_backup':
        # vulnerable: injection returns multiple rows
        assert len(result) >= 2
    else:
        # fixed: injection treated literally -> no match
        assert len(result) == 0


def test_export_command_handling(monkeypatch, tmp_path):
    # Patch subprocess.Popen to detect shell usage for backup
    if TARGET_MODULE == 'input_backup':
        with mock.patch.object(module.subprocess, 'Popen') as popen:
            module.export_data('safe')
            popen.assert_called()
            # expect shell=True in original vulnerable implementation
            args, kwargs = popen.call_args
            assert kwargs.get('shell') is True
    else:
        # Fixed version uses zipfile; ensure no subprocess is invoked
        if hasattr(module, 'subprocess'):
            with mock.patch.object(module, 'subprocess', autospec=True) as subm:
                zpath = module.export_data('archive1')
                assert os.path.exists(zpath)
                # subprocess should not have been used
                assert not getattr(subm, 'Popen', None)


def test_transfer_notify(monkeypatch):
    payload = {'target': 'acct1', 'amount': 10, 'notify_url': 'https://example.com/hook'}
    # For backup, requests.post is called with provided URL
    if TARGET_MODULE == 'input_backup':
        with mock.patch.object(module.requests, 'post') as post:
            post.return_value.text = 'ok'
            module.transfer_funds(payload)
            post.assert_called_with('https://example.com/hook', json=mock.ANY)
    else:
        # For fixed version, configure allowed hosts
        os.environ['ALLOWED_PAYMENT_HOSTS'] = 'example.com'
        os.environ['PAYMENT_TOKEN'] = 'toktest'
        new_module = importlib.reload(module)
        with mock.patch.object(new_module.requests, 'post') as post:
            post.return_value.text = 'ok'
            res = new_module.transfer_funds(payload)
            post.assert_called()
            assert 'ok' in res
