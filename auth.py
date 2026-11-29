# ==============================================================================
# auth.py  -  Login / Register (Feature F1, Activity 3)
# Owner: Bharat Gangil (S26CSEU0593)  - Team Leader
# ==============================================================================
"""Secure sign-up and sign-in.

Passwords are never stored as plain text. We store a random SALT and a
PBKDF2-SHA256 HASH of (salt + password) in users.json.
"""
import hashlib
import hmac
import os
import re

USERNAME_RULE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
MIN_PASSWORD = 6
MAX_ATTEMPTS = 3
ITERATIONS = 100_000

# failed-attempt counter lives in memory: {username: count}
_failed = {}


def hash_password(password, salt=None):
    """Return (salt_hex, hash_hex). A new salt is generated for new users."""
    salt_bytes = bytes.fromhex(salt) if salt else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 salt_bytes, ITERATIONS)
    return salt_bytes.hex(), digest.hex()


def validate_username(username):
    """Return an error message, or '' when the username is acceptable."""
    if not username:
        return "Username cannot be empty."
    if not USERNAME_RULE.match(username):
        return "Username: 3-20 letters, digits or underscore only."
    return ""


def validate_password(password):
    """Return an error message, or '' when the password is acceptable."""
    if len(password) < MIN_PASSWORD:
        return f"Password must have at least {MIN_PASSWORD} characters."
    if not any(ch.isdigit() for ch in password):
        return "Password must contain at least one digit."
    if not any(ch.isalpha() for ch in password):
        return "Password must contain at least one letter."
    return ""


def register(users, username, password, confirm, full_name):
    """Create an account inside the `users` dictionary.

    Returns (ok, message). `users` maps lowercase username -> record dict.
    """
    username = username.strip()
    error = validate_username(username)
    if error:
        return False, error
    if not full_name.strip():
        return False, "Please enter your full name."
    error = validate_password(password)
    if error:
        return False, error
    if password != confirm:
        return False, "Passwords do not match."
    key = username.lower()
    if key in users:
        return False, "That username is already taken."
    salt, digest = hash_password(password)
    users[key] = {"username": username, "full_name": full_name.strip(),
                  "salt": salt, "hash": digest}
    return True, "Account created. You can sign in now."


def login(users, username, password):
    """Check credentials. Returns (ok, message, user_record_or_None).

    After MAX_ATTEMPTS wrong passwords the account is locked for this session.
    """
    key = username.strip().lower()
    if not key or not password:
        return False, "Enter both username and password.", None
    if _failed.get(key, 0) >= MAX_ATTEMPTS:
        return False, "Too many wrong attempts. Restart the app to try again.", None
    record = users.get(key)
    if record is None:
        return False, "No account with that username.", None
    _, digest = hash_password(password, record["salt"])
    # compare_digest avoids timing attacks
    if hmac.compare_digest(digest, record["hash"]):
        _failed.pop(key, None)
        return True, "Welcome back!", record
    _failed[key] = _failed.get(key, 0) + 1
    left = MAX_ATTEMPTS - _failed[key]
    return False, f"Wrong password. {left} attempt(s) left.", None


def change_password(users, username, old, new, confirm):
    """Change a password after checking the old one."""
    ok, message, record = login(users, username, old)
    if not ok:
        return False, message
    error = validate_password(new)
    if error:
        return False, error
    if new != confirm:
        return False, "New passwords do not match."
    record["salt"], record["hash"] = hash_password(new)
    return True, "Password changed."


def reset_attempts():
    """Used by the unit tests."""
    _failed.clear()
