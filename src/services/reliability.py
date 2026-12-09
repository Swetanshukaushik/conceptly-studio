"""Failure classes, the provider circuit breaker and the daily/monthly budget.

One credit failure must pause the queue, not fail every job behind it; a validation failure is repaired, a bug is parked with its trace.
Spend is read from the usage log that every paid call already writes (`src/services/media/usage.py`); test rows are ignored.
"""
import datetime
import json
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional

from src.services.config_loader import load_json

_lock = threading.Lock()

# order matters: the first class whose pattern matches wins
_PATTERNS = [
    ("quota", r"credits? (are )?(finished|depleted|exhausted)|insufficient[_ ]quota|prepayment|\b402\b|\b429\b|quota|rate limit|resource_exhausted|billing"),
    ("provider", r"\b50[0234]\b|timed? ?out|timeout|connection (reset|refused|error)|temporarily unavailable|overloaded|ssl|unreachable|returned no (image|video)"),
    ("validation", r"failed validation|must cover beats|verification|failed qa standards|renderer lint|scene plan|no scene|lint"),
]


def classify_error(message: Any) -> str:
    """quota | provider | validation | bug. `message` may be an exception or text."""
    text = f"{type(message).__name__}: {message}" if isinstance(message, BaseException) else str(message or "")
    low = text.lower()
    for name, pat in _PATTERNS:
        if re.search(pat, low):
            return name
    return "bug"


def _state_path() -> str:
    from src.core.config import settings
    return os.path.join(settings.LOCAL_STORAGE_DIR, "breaker.json")


class Breaker:
    """A persistent pause for the whole queue. Open means: do not start paid work until `until`."""

    @staticmethod
    def status(now: Optional[float] = None) -> Dict[str, Any]:
        now = now or time.time()
        try:
            with open(_state_path(), encoding="utf-8") as f:
                s = json.load(f)
        except (OSError, ValueError):
            return {"open": False}
        if float(s.get("until", 0)) <= now:
            return {"open": False}
        return {"open": True, "until": s["until"], "reason": s.get("reason", ""), "klass": s.get("klass", "")}

    @staticmethod
    def trip(klass: str, reason: str, now: Optional[float] = None) -> None:
        minutes = load_json("budget.json")["breaker_minutes"].get(klass)
        if not minutes:
            return
        until = (now or time.time()) + 60 * float(minutes)
        with _lock:
            os.makedirs(os.path.dirname(_state_path()), exist_ok=True)
            with open(_state_path(), "w", encoding="utf-8") as f:
                json.dump({"until": until, "klass": klass, "reason": str(reason)[:200]}, f)

    @staticmethod
    def reset() -> None:
        try:
            os.remove(_state_path())
        except OSError:
            pass


def _rows(path: Optional[str] = None) -> List[Dict[str, Any]]:
    from src.services.media.usage import log_path
    out = []
    try:
        with open(path or log_path(), encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return [r for r in out if r.get("source") != "test"]


def spend_report(now: Optional[datetime.datetime] = None, path: Optional[str] = None) -> Dict[str, Any]:
    """Spend today, this month, the last 7 days, by tier and by model, against the caps in config/budget.json."""
    now = now or datetime.datetime.now(); cfg = load_json("budget.json")
    day, month = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m"); week_ago = (now - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    today = mon = week = 0.0; by_tier: Dict[str, float] = {}; by_model: Dict[str, float] = {}; per_day: Dict[str, float] = {}
    for r in _rows(path):
        cost = float(r.get("cost_usd") or 0)
        if not cost or r.get("status") == "failed":
            continue
        ts = str(r.get("ts", ""))[:10]
        if ts == day: today += cost
        if ts[:7] == month: mon += cost
        if ts >= week_ago: week += cost; per_day[ts] = round(per_day.get(ts, 0) + cost, 4)
        if ts[:7] == month:
            by_tier[r.get("tier") or "scripts"] = round(by_tier.get(r.get("tier") or "scripts", 0) + cost, 4)
            by_model[r.get("model") or "?"] = round(by_model.get(r.get("model") or "?", 0) + cost, 4)
    d_cap, m_cap, frac = float(cfg["daily_usd"]), float(cfg["monthly_usd"]), float(cfg["alert_fraction"])
    return {"today_usd": round(today, 4), "week_usd": round(week, 4), "month_usd": round(mon, 4), "daily_cap_usd": d_cap, "monthly_cap_usd": m_cap,
            "daily_alert": today >= frac * d_cap, "monthly_alert": mon >= frac * m_cap, "daily_exceeded": today >= d_cap, "monthly_exceeded": mon >= m_cap,
            "by_tier_month": by_tier, "by_model_month": by_model, "per_day_7d": dict(sorted(per_day.items())), "breaker": Breaker.status()}


def can_start_paid_work(now: Optional[datetime.datetime] = None, path: Optional[str] = None) -> Dict[str, Any]:
    """{ok, why}: False while the breaker is open or a cap is already spent. Work waits instead of failing."""
    b = Breaker.status()
    if b["open"]:
        return {"ok": False, "why": f"paused after a {b.get('klass')} problem: {b.get('reason', '')}", "until": b["until"]}
    r = spend_report(now, path)
    if r["daily_exceeded"]:
        return {"ok": False, "why": f"daily budget of ${r['daily_cap_usd']:.2f} is spent (${r['today_usd']:.2f})"}
    if r["monthly_exceeded"]:
        return {"ok": False, "why": f"monthly budget of ${r['monthly_cap_usd']:.2f} is spent (${r['month_usd']:.2f})"}
    return {"ok": True, "why": ""}
