import hashlib
import secrets
from datetime import timedelta

LIFETIME = timedelta(hours=1)


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(now):
    token = secrets.token_urlsafe(32)  # Long, random, impossible to guess
    record = {"hash": _hash(token), "expires": now + LIFETIME, "used": False}
    return token, record  # Email the token. Store only the record.


def check_token(token, record, now):
    if record["used"] or now > record["expires"]:
        return False
    return secrets.compare_digest(_hash(token), record["hash"])


def use_token(record):
    record["used"] = True
