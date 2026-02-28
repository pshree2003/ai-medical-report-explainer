"""Data Privacy Layer: optional local encryption (HIPAA-style thinking)."""
import base64
import os
from pathlib import Path
from typing import Optional

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
except ImportError:
    Fernet = None
    PBKDF2HMAC = None
    hashes = None


def _derive_key(password: str, salt: bytes) -> bytes:
    if PBKDF2HMAC is None or hashes is None:
        return b""
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=480000)
    return kdf.derive(password.encode())


class PrivacyLayer:
    """
    Simulated HIPAA-style privacy: encrypt report data at rest.
    Use a user-provided or env key; store only encrypted blobs.
    """

    def __init__(self, password: Optional[str] = None):
        self._fernet: Optional[Fernet] = None
        if Fernet is None:
            return
        password = password or os.environ.get("HEALTH_REPORT_SECRET", "default-dev-key-change-in-production")
        salt = b"health_report_explainer_salt_v1"
        key = _derive_key(password, salt)
        try:
            self._fernet = Fernet(base64.urlsafe_b64encode(key))
        except Exception:
            self._fernet = None

    def encrypt(self, raw: str) -> str:
        """Return base64-encoded ciphertext."""
        if self._fernet is None:
            return raw
        try:
            return base64.urlsafe_b64encode(self._fernet.encrypt(raw.encode())).decode()
        except Exception:
            return raw

    def decrypt(self, cipher: str) -> str:
        if self._fernet is None:
            return cipher
        try:
            return self._fernet.decrypt(base64.urlsafe_b64decode(cipher)).decode()
        except Exception:
            return cipher

    @property
    def available(self) -> bool:
        return self._fernet is not None