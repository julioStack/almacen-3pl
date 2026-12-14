import base64
import binascii
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Actor:
    id: int
    email: str
    name: str
    role: str
    client_id: int | None

    def public(self):
        return {"email": self.email, "name": self.name, "role": self.role, "client_id": self.client_id}


def key_digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_password(value: str, salt: bytes | None = None) -> str:
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.scrypt(value.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"{salt.hex()}:{digest.hex()}"


def valid_password(value: str, stored: str) -> bool:
    salt, _, _ = stored.partition(":")
    return hmac.compare_digest(hash_password(value, bytes.fromhex(salt)), stored)


def issue_token(identifier: int, secret: str, instant: datetime) -> str:
    expiry = int((instant + timedelta(hours=8)).timestamp())
    payload = {"sub": identifier, "exp": expiry, "nonce": secrets.token_urlsafe(9)}
    data = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    signature = hmac.new(secret.encode(), data.encode(), "sha256").hexdigest()
    return f"{data}.{signature}"


def token_subject(token: str, secret: str, instant: datetime) -> int | None:
    if len(token) > 1024:
        return None
    data, separator, signature = token.partition(".")
    expected = hmac.new(secret.encode(), data.encode(), "sha256").hexdigest()
    if not separator or not signature.isascii() or not hmac.compare_digest(expected, signature):
        return None
    try:
        encoded = data + "=" * (-len(data) % 4)
        payload = json.loads(base64.urlsafe_b64decode(encoded))
        return int(payload["sub"]) if payload["exp"] > instant.timestamp() else None
    except (ValueError, TypeError, KeyError, binascii.Error):
        return None
