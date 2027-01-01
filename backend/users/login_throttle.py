from hashlib import sha256

from django.core.cache import cache

from users.models import User

MAX_ATTEMPTS = 10
WINDOW_SECONDS = 15 * 60


def register_login_attempt(email: str) -> bool:
    """Count a login attempt for the account and return whether it may proceed.

    Keyed by account because every website login reaches us from the same few proxy IPs.
    """
    key = _get_cache_key(email)
    cache.add(key, 0, WINDOW_SECONDS)

    try:
        attempts = cache.incr(key)
    except ValueError:
        # The key can expire between add and incr.
        return True

    return attempts <= MAX_ATTEMPTS


def reset_login_attempts(email: str) -> None:
    """Give the account a fresh allowance once its owner has proven their identity."""
    cache.delete(_get_cache_key(email))


def _get_cache_key(email: str) -> str:
    normalized_email = User.objects.normalize_email(email)
    return f"login-attempts:{sha256(normalized_email.encode()).hexdigest()}"
