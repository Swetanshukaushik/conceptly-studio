"""Posting copy for a finished reel (title, caption, hashtags): one cheap call, stored with the job so publishing needs no manual writing."""
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from src.services.config_loader import load_json


class PublishMeta(BaseModel):
    title: str = ""
    caption: str = ""
    hashtags: List[str] = Field(default_factory=list)


def clean(meta: PublishMeta) -> Dict[str, Any]:
    tags = []
    for t in meta.hashtags:
        t = "".join(ch for ch in str(t).lower().lstrip("#").replace(" ", "") if ch.isalnum())
        if t and t not in tags:
            tags.append(t)
    return {"title": meta.title.strip()[:60], "caption": meta.caption.strip()[:300], "hashtags": tags[:10]}


def generate(script: Dict[str, Any], topic: str, class_level: Any, tier: Any = None, provider: str = "AUTO", ask: Optional[Callable] = None) -> Optional[Dict[str, Any]]:
    """The title, caption and hashtags for this reel, or None if the call failed (nothing is stored, the reel is not affected)."""
    cfg = load_json("pipeline.json").get("publish_metadata") or {}
    scenes = (script.get("storyboard") or {}).get("scenes", [])
    narration = " ".join(s.get("spoken_line", "") for s in scenes) or " ".join(a.get("spoken_text", "") for a in script.get("acts", []))
    prompt = cfg["prompt"].replace("{topic}", topic).replace("{level}", str(class_level or "general")).replace("{narration}", narration[:2500])
    try:
        from src.services.media.usage import check_budget
        check_budget("publish metadata")
        if ask:
            res = ask(prompt)
        else:
            from src.services.llm_factory import LLMFactory
            if tier is None:
                from src.models.schemas import ReelGenerationTier
                tier = ReelGenerationTier.FREE
            res = LLMFactory.generate_json(system_prompt="You write concise, honest social copy.", user_prompt=prompt, response_model=PublishMeta, tier=tier, provider=provider, profile=cfg.get("profile", "lite"))
        out = clean(res)
        return out if out["title"] else None
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("metadata.generate", _e)
        return None
