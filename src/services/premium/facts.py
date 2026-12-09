"""Source-backed fact check for history and biology narrations: retrieve encyclopedia extracts for the topic, then one model call
lists the checkable claims and judges each against those extracts only. Sources and verdicts are stored with the job."""
import json
import re
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from src.services.premium import style

WIKI = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "ConceptlyStudio/1.0 (contact@conceptly.app)"}


def _get_json(params: Dict[str, Any]) -> Dict[str, Any]:
    req = urllib.request.Request(WIKI + "?" + urllib.parse.urlencode(params), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


def _clean_topic(topic: str) -> str:
    t = topic.strip()
    for lead in ("the ", "a ", "an ", "how ", "why "):
        if t.lower().startswith(lead):
            t = t[len(lead):]
    return t


def _terms(text: str) -> set:
    stop = set(style.cfg()["facts"]["stopwords"])
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if (len(w) > 3 and w not in stop) or w.isdigit()}


def select_passages(text: str, narration: str, budget: int) -> str:
    """Long articles are cut to the paragraphs that talk about what the narration claims (plus the opening summary), in their original order,
    instead of keeping only the first few thousand characters."""
    if len(text) <= budget:
        return text
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n(?=[A-Z])", text) if p.strip()]
    want = _terms(narration)
    scored = sorted(range(len(paras)), key=lambda i: (-len(want & _terms(paras[i])) / (1 + len(paras[i]) / 1500), i))
    chosen, used = {0}, len(paras[0][:budget // 4]) if paras else 0
    for i in scored:
        if i in chosen or not (want & _terms(paras[i])):
            continue
        piece = len(paras[i])
        if used + piece > budget:
            continue
        chosen.add(i); used += piece
    return "\n\n".join(paras[i][: budget // 4] if i == 0 and len(chosen) > 1 else paras[i] for i in sorted(chosen))[:budget]


class _Titles(BaseModel):
    titles: List[str] = Field(default_factory=list)


def suggest_titles(narration: str, topic: str, subject: str = "", tier: Any = None, provider: str = "AUTO", ask: Optional[Callable] = None) -> List[str]:
    """One small call names the encyclopedia articles that cover what the narration states. They are only looked up (a missing title is dropped);
    the verdicts still come from the retrieved text alone. Never raises."""
    cfg = style.cfg()["facts"]
    prompt = cfg["title_prompt"].replace("{max}", str(cfg["max_suggested_titles"])).replace("{topic}", topic).replace("{subject}", subject).replace("{narration}", narration)
    try:
        from src.services.media.usage import check_budget
        check_budget("fact sources")
        if ask:
            out = ask(prompt)
        else:
            from src.services.llm_factory import LLMFactory
            if tier is None:
                from src.models.schemas import ReelGenerationTier
                tier = ReelGenerationTier.PREMIUM
            out = LLMFactory.generate_json(system_prompt="You know Wikipedia's article titles well.", user_prompt=prompt, response_model=_Titles, tier=tier, provider=provider, profile="lite")
        titles = out.titles if hasattr(out, "titles") else out
        return [str(t).strip() for t in titles if str(t).strip()][: cfg["max_suggested_titles"]]
    except Exception:
        return []


def retrieve_sources(topic: str, subject: str = "", fetch: Optional[Callable] = None, narration: str = "", suggested: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Encyclopedia articles for the topic as plain-text extracts: the topic title alone first (best match for the event or
    structure itself), then topic plus subject. Returns [] when nothing could be fetched."""
    cfg = style.cfg()["facts"]; fetch = fetch or _get_json
    local = []
    try:   # approved local texts come first: what you put in config/knowledge/ is checked before any encyclopedia search
        from src.services import knowledge
        for hit in knowledge.search(f"{topic} {narration}"[:1500], k=3):
            local.append({"title": f"{hit['title']} (local)", "url": f"local:{hit['file']}", "text": hit["text"]})
    except Exception:
        local = []
    titles: List[str] = []
    try:
        exact = list(suggested or []) + [topic.strip(), _clean_topic(topic), _clean_topic(topic).title()]
        probe = fetch({"action": "query", "titles": "|".join(dict.fromkeys(exact)), "redirects": 1, "format": "json"})
        for page in probe.get("query", {}).get("pages", {}).values():   # an article whose title IS the topic beats any search hit
            if "missing" not in page and page.get("title") and page["title"] not in titles:
                titles.append(page["title"])
        queries = [topic.strip(), _clean_topic(topic), f"{topic} {subject}".strip()]
        if narration:   # the narration's own key terms find the specific articles (the action potential, not just the neuron)
            ordered = list(dict.fromkeys(w for w in re.findall(r"[a-z0-9]+", narration.lower()) if w in _terms(narration)))
            queries.insert(0, " ".join([_clean_topic(topic).lower()] + [w for w in ordered if w not in topic.lower()][: cfg["narration_query_terms"]]))
        for q in dict.fromkeys(queries):
            if len(titles) >= cfg["max_sources"]:
                break
            hits = fetch({"action": "query", "list": "search", "srsearch": q, "srlimit": cfg["max_sources"], "format": "json"})["query"]["search"]
            for h in hits:
                if h["title"] not in titles and not re.search(cfg["skip_title_pattern"], h["title"]):   # list and index pages are never evidence for a claim
                    titles.append(h["title"])
        titles = titles[: cfg["max_sources"]]
        if not titles:
            return local
        pages = []
        for title in titles:   # the API returns a full-text extract for one page per request
            data = fetch({"action": "query", "prop": "extracts", "explaintext": 1, "exsectionformat": "plain", "titles": title, "format": "json", "redirects": 1})
            pages += list(data.get("query", {}).get("pages", {}).values())
    except Exception:
        return local
    order = {t: i for i, t in enumerate(titles)}
    pages = sorted(pages, key=lambda p: order.get(p.get("title", ""), 99))
    out = []
    for page in pages:
        text = (page.get("extract") or "").strip()
        if text:
            out.append({"title": page.get("title", ""), "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page.get("title", "").replace(" ", "_")), "text": select_passages(text, narration, cfg["max_source_chars"]) if narration else text[: cfg["max_source_chars"]]})
    return (local + out)[: cfg["max_sources"] + len(local)]


class _Claim(BaseModel):
    claim: str
    verdict: str = "unverified"
    source: str = ""
    note: str = ""


class _Verdicts(BaseModel):
    claims: List[_Claim] = Field(default_factory=list)


def verify_narration(narration: str, topic: str, subject: str = "", tier: Any = None, provider: str = "AUTO",
                     fetch: Optional[Callable] = None, ask: Optional[Callable] = None, suggest_fn: Optional[Callable] = None) -> Dict[str, Any]:
    """Returns {status: verified|flagged|unverified|skipped, claims, sources, supported, contradicted, unverified, note}. Never raises."""
    cfg = style.cfg()["facts"]
    suggested = suggest_fn(narration, topic, subject) if suggest_fn else ([] if fetch else suggest_titles(narration, topic, subject, tier, provider))   # live runs ask; offline fakes do not
    sources = retrieve_sources(topic, subject, fetch, narration, suggested)
    if not sources:
        return {"status": "skipped", "claims": [], "sources": [], "supported": 0, "contradicted": 0, "unverified": 0, "note": "no sources could be retrieved"}
    prompt = cfg["prompt"].replace("{narration}", narration).replace("{sources}", "\n\n".join(f"[{s['title']}]\n{s['text']}" for s in sources))
    try:
        from src.services.media.usage import check_budget
        check_budget("fact check")
        if ask:
            verdicts = ask(prompt)
        else:
            from src.services.llm_factory import LLMFactory
            if tier is None:
                from src.models.schemas import ReelGenerationTier
                tier = ReelGenerationTier.PREMIUM
            verdicts = LLMFactory.generate_json(system_prompt="You are a careful fact checker. Judge only against the sources given.", user_prompt=prompt,
                                                response_model=_Verdicts, tier=tier, provider=provider, profile="lite")
    except Exception as e:
        return {"status": "skipped", "claims": [], "sources": [{"title": s["title"], "url": s["url"]} for s in sources], "supported": 0, "contradicted": 0,
                "unverified": 0, "note": f"fact check unavailable ({str(e)[:80]})"}
    claims = [c.model_dump() if hasattr(c, "model_dump") else c for c in verdicts.claims][: cfg["max_claims"]]
    count = lambda v: sum(1 for c in claims if c["verdict"] == v)
    sup, con, unv = count("supported"), count("contradicted"), count("unverified")
    if con:
        status = "flagged"
    elif claims and sup / len(claims) >= cfg["min_supported_fraction"]:
        status = "verified"
    else:
        status = "unverified"
    return {"status": status, "claims": claims, "sources": [{"title": s["title"], "url": s["url"]} for s in sources], "supported": sup, "contradicted": con, "unverified": unv, "note": ""}
