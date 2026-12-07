import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from operator_auth import OperatorAuth


class AuthTests(unittest.TestCase):
    def test_password_session_logout_and_expiry(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'operator.json'
            salt=b'synthetic-test-salt'
            password='offline-test-password'
            path.write_text(json.dumps({'salt':salt.hex(),'hash':hashlib.scrypt(
                password.encode(),salt=salt,n=16384,r=8,p=1).hex()}))
            auth=OperatorAuth(path)
            self.assertIsNone(auth.login('incorrect'))
            token=auth.login(password)
            self.assertTrue(auth.valid(token))
            self.assertFalse(auth.valid('forged'))
            auth.logout(token)
            self.assertFalse(auth.valid(token))
            with patch('operator_auth.time.monotonic',return_value=100):
                token=auth.login(password)
            with patch('operator_auth.time.monotonic',return_value=3701):
                self.assertFalse(auth.valid(token))

    def test_missing_account_and_rate_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            auth=OperatorAuth(Path(folder)/'missing')
            for _ in range(5):
                self.assertIsNone(auth.login('bad'))
            with self.assertRaises(ValueError):
                auth.login('bad')
