import hashlib

from django.core.cache import cache

from .audit import client_ip


def _key(scope, ident):
    return "rl:" + scope + ":" + hashlib.sha256(str(ident).encode()).hexdigest()[:32]


def hit(scope, ident, limit, window_seconds):
    """Record a hit. Returns True if the caller is still within the limit."""
    key = _key(scope, ident)
    added = cache.add(key, 1, window_seconds)
    if added:
        return True
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, window_seconds)
        count = 1
    return count <= limit


def is_limited(scope, ident, limit):
    return (cache.get(_key(scope, ident)) or 0) >= limit


def reset(scope, ident):
    cache.delete(_key(scope, ident))


def request_allowed(request, scope, limit, window_seconds):
    return hit(scope, client_ip(request) or "unknown", limit, window_seconds)
