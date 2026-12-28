import hashlib
import hmac
import secrets

SCRYPT_N = 2**17
SCRYPT_MAX_MEMORY = 256 * 1024 * 1024


def derive_password_key(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=8, p=1,
        maxmem=SCRYPT_MAX_MEMORY,
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{derive_password_key(password, salt).hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    salt, key = stored_hash.split(":")
    return hmac.compare_digest(
        derive_password_key(password, bytes.fromhex(salt)), bytes.fromhex(key)
    )


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
