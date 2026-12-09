"""Style bible and people policy for generated stills: one style block shared by every image of a reel, a negative list, and
a sanitiser that keeps prompts free of text requests, named people and likeness hooks."""
import contextlib
import contextvars
import copy
import re
from typing import Any, Dict, List, Optional

from src.services.config_loader import load_json


_TIER: contextvars.ContextVar = contextvars.ContextVar("premium_tier", default=None)


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def cfg() -> Dict[str, Any]:
    """config/premium.json, with the running tier's `tier_overrides` laid over it (see `tier_scope`). A tier with no overrides gets the file itself."""
    base = load_json("premium.json")
    over = (base.get("tier_overrides") or {}).get(_TIER.get() or "")
    return _merge(base, over) if over else base


@contextlib.contextmanager
def tier_scope(tier: Any):
    """Everything inside the block reads that tier's settings, so a tier can change the clip limit or rules without a second copy of the pipeline."""
    from src.services.tiers import get_tier
    token = _TIER.set(get_tier(getattr(tier, "value", tier))["key"])
    try:
        yield
    finally:
        _TIER.reset(token)


def style_for(pack: Optional[str]) -> Dict[str, Any]:
    styles = cfg()["styles"]
    return styles.get(pack or "", styles["default"])


def style_block(pack: Optional[str]) -> str:
    return cfg()["style_template"].format(**{k: style_for(pack).get(k, "") for k in ("medium", "palette", "lighting", "lens", "era_note")}).replace("  ", " ").strip()


def sanitize_prompt(prompt: str, named_people: Optional[List[str]] = None) -> Dict[str, Any]:
    """Returns {prompt, notes}. Named people become a generic figure; text-request phrases are removed."""
    policy = cfg()["policy"]; notes: List[str] = []; text = " ".join((prompt or "").split())
    for name in sorted({n.strip() for n in (named_people or []) if n and n.strip()}, key=len, reverse=True):
        parts = [name] + [p for p in name.split() if len(p) > 3 and p[0].isupper()]
        for variant in parts:
            if re.search(re.escape(variant), text, flags=re.I):
                text = re.sub(re.escape(variant), policy["named_person_replacement"], text, flags=re.I)
                notes.append(f"replaced the name '{variant}' with a generic figure")
    for phrase in policy["banned_prompt_phrases"]:
        if re.search(re.escape(phrase), text, flags=re.I):
            text = re.sub(re.escape(phrase), "", text, flags=re.I); notes.append(f"removed '{phrase}'")
    text = " ".join(text.split())[: policy["max_prompt_chars"]]
    if any(n and n.strip() for n in (named_people or [])):   # a real person was in mind: the picture may not show a face at all
        text = text.rstrip() + policy["named_person_composition"]
        notes.append("real person in mind: composed from behind or in silhouette, no face")
    return {"prompt": text, "notes": notes}


def full_prompt(pack: Optional[str], shot_prompt: str, avoid: Optional[List[str]] = None) -> str:
    extra = (" Avoid: " + "; ".join(avoid) + ".") if avoid else ""
    return f"{style_block(pack)}\n\nScene: {shot_prompt}\n\n{cfg()['negative']}{extra}"
