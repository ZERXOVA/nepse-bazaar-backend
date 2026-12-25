"""Lazy cache: use fresh data, otherwise fetch, otherwise fall back to old data."""
import logging

from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

MARKET = 60 * 60
DAILY = 24 * 60 * 60
REFERENCE = 60 * 24 * 60 * 60
RETRY_AFTER_FAILURE = 60


class MarketDataUnavailable(Exception):
    pass


def get_cached(key, ttl, loader):
    """Return {"data", "last_updated", "stale", "refreshed"}."""
    entry = cache.get(f"data:{key}")
    now = timezone.now()
    if entry and (now - entry["at"]).total_seconds() < ttl:
        return _result(entry, stale=False)
    if not cache.get(f"failed:{key}"):
        try:
            entry = {"data": loader(), "at": now}
            cache.set(f"data:{key}", entry, timeout=None)  # keep it for stale fallback
            return _result(entry, stale=False, refreshed=True)
        except Exception:
            logger.warning("Could not refresh %s", key, exc_info=True)
            cache.set(f"failed:{key}", True, RETRY_AFTER_FAILURE)
    if entry:
        return _result(entry, stale=True)
    raise MarketDataUnavailable("Market data is temporarily unavailable. Please try again soon.")


def _result(entry, stale, refreshed=False):
    return {"data": entry["data"], "last_updated": entry["at"].isoformat(),
            "stale": stale, "refreshed": refreshed}
