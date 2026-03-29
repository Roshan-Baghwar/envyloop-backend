import base64
import os
from cryptography.fernet import Fernet
from app.core.config import SECRET_KEY

# Derive a 32-byte Fernet key from the app SECRET_KEY
def _get_fernet() -> Fernet:
    # Pad or trim SECRET_KEY to 32 bytes, then base64 encode it
    key_bytes = SECRET_KEY.encode()[:32].ljust(32, b'0')
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


def encrypt(plain_text: str) -> str:
    f = _get_fernet()
    return f.encrypt(plain_text.encode()).decode()


def decrypt(cipher_text: str) -> str:
    f = _get_fernet()
    return f.decrypt(cipher_text.encode()).decode()