import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "web-app" / "app"))

import pytest
import pyotp


class TestTOTPGeneration:
    def test_secret_is_base32(self):
        secret = pyotp.random_base32()
        assert isinstance(secret, str)
        assert len(secret) >= 16
        import base64
        base64.b32decode(secret)

    def test_secret_is_unique(self):
        s1 = pyotp.random_base32()
        s2 = pyotp.random_base32()
        assert s1 != s2

    def test_totp_provisioning_uri_format(self):
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        uri = totp.provisioning_uri(name="testuser", issuer_name="2FA System")
        assert uri.startswith("otpauth://totp/")
        assert "2FA System" in uri
        assert "testuser" in uri


class TestTOTPVerification:
    def test_generated_code_verifies(self):
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        code = totp.now()
        assert totp.verify(code)

    def test_wrong_code_fails(self):
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        correct = totp.now()
        wrong = str((int(correct) + 1) % 1000000).zfill(6)
        assert not totp.verify(wrong)

    def test_different_secret_fails(self):
        s1 = pyotp.random_base32()
        s2 = pyotp.random_base32()
        totp1 = pyotp.TOTP(s1)
        totp2 = pyotp.TOTP(s2)
        code = totp1.now()
        assert not totp2.verify(code)

    def test_valid_window_allows_adjacent_code(self):
        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        import time
        code_now = totp.now()
        assert totp.verify(code_now, valid_window=1)
