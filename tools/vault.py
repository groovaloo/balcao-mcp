"""Session cookies encrypted at rest. No default key, on purpose."""
import json
import os
import re
from pathlib import Path

from cryptography.fernet import Fernet


def _path(user_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", user_id):
        raise ValueError("invalid user_id")
    return Path(os.environ.get("BALCAO_DATA", "data")) / f"{user_id}.session"


def _fernet():
    key = os.environ.get("BALCAO_KEY")
    if not key:
        raise RuntimeError("Set BALCAO_KEY (see README).")
    return Fernet(key.encode())


def save(user_id, cookie_list):
    token = _fernet().encrypt(json.dumps(cookie_list).encode())
    path = _path(user_id)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_bytes(token)
    path.chmod(0o600)


def load(user_id):
    path = _path(user_id)
    if not path.exists():
        return None
    return json.loads(_fernet().decrypt(path.read_bytes()))
