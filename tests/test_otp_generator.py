import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "otp-service" / "app"))

import pytest
from datetime import datetime, timezone, timedelta
from otp_generator import generate_otp, verify_otp, get_otp_expiry
from config import OTP_LENGTH, OTP_TTL_SECONDS, PBKDF2_ITERATIONS


class TestGenerateOTP:
    def test_returns_tuple_of_three(self):
        result = generate_otp()
        assert isinstance(result, tuple)
        assert len(result) == 3

    def test_code_is_numeric_string(self):
        code, salt, hashed = generate_otp()
        assert isinstance(code, str)
        assert code.isdigit()
        assert len(code) == OTP_LENGTH

    def test_salt_is_hex_string(self):
        code, salt, hashed = generate_otp()
        assert isinstance(salt, str)
        assert len(salt) == 64
        int(salt, 16)

    def test_hash_is_hex_string(self):
        code, salt, hashed = generate_otp()
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        int(hashed, 16)

    def test_consecutive_calls_differ(self):
        r1 = generate_otp()
        r2 = generate_otp()
        assert r1 != r2


class TestVerifyOTP:
    def test_valid_code_returns_true(self):
        code, salt, hashed = generate_otp()
        assert verify_otp(code, salt, hashed) is True

    def test_invalid_code_returns_false(self):
        code, salt, hashed = generate_otp()
        wrong_code = str((int(code) + 1) % 10 ** OTP_LENGTH).zfill(OTP_LENGTH)
        assert verify_otp(wrong_code, salt, hashed) is False

    def test_wrong_salt_returns_false(self):
        code, salt, hashed = generate_otp()
        other_salt = "0" * 64
        assert verify_otp(code, other_salt, hashed) is False

    def test_wrong_hash_returns_false(self):
        code, salt, hashed = generate_otp()
        other_hash = "0" * len(hashed)
        assert verify_otp(code, salt, other_hash) is False

    def test_empty_code_returns_false(self):
        _, salt, hashed = generate_otp()
        assert verify_otp("", salt, hashed) is False


class TestGetOTPExpiry:
    def test_returns_datetime(self):
        expiry = get_otp_expiry()
        assert isinstance(expiry, datetime)

    def test_expiry_is_in_future(self):
        expiry = get_otp_expiry()
        assert expiry > datetime.now(timezone.utc)

    def test_expiry_equals_ttl(self):
        expiry = get_otp_expiry()
        now = datetime.now(timezone.utc)
        diff = (expiry - now).total_seconds()
        assert abs(diff - OTP_TTL_SECONDS) < 5
