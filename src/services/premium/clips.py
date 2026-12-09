"""Premium Video: turns the approved stills of a few chosen beats into short video clips (image-to-video through the spend gateway).

A clip is only ever made from a still the reviewer already accepted, is checked for drift on a contact sheet of its frames, and is
extracted to a frame sequence the renderer plays back frame-exactly. Anything that goes wrong (cap, provider, drift, ffmpeg) leaves the
beat as its still with a camera move, so a clip can never fail the reel."""
import hashlib
import os
import shutil
import subprocess
from typing import Any, Callable, Dict, List, Optional

from src.services.media.ledger import BudgetExceeded
from src.services.media.providers import ClipRequest, MediaGateway, ProviderError, video_config
from src.services.premium import clip_motion, clip_prompt, style


def default_clip_judge(sheet_path: str, narration: str, motion: str) -> Dict[str, Any]:
    from src.services.vision_judge import ask_image
    prompt = style.cfg()["clips"]["judge_prompt"].replace("{narration}", narration).replace("{motion}", motion)
    data = ask_image(sheet_path, prompt)
    return {"score": float(data.get("score", 0)), "issues": [str(i) for i in data.get("issues", [])][:4]}


def clip_key(still_bytes: bytes, motion: str, ambient: str = "", camera: str = "") -> str:
    """Identity of a paid clip: the picture and the intent (motion, ambient, camera). Rewording the fixed boilerplate does not change it, so paid clips stay reusable."""
    return "clip|" + hashlib.sha256(still_bytes).hexdigest()[:24] + "|" + "|".join(t.strip().lower() for t in (motion, ambient or "", camera or ""))


build_prompt = clip_prompt.build_prompt


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg") or next((p for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg") if os.path.exists(p)), None)
    if not path:
        raise RuntimeError("ffmpeg not found")
    return path


def extract_frames(mp4_path: str, out_dir: str, fps: int, width: int, max_seconds: float, quality: int) -> int:
    shutil.rmtree(out_dir, ignore_errors=True); os.makedirs(out_dir, exist_ok=True)
    subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", mp4_path, "-t", f"{max_seconds:.2f}", "-vf", f"fps={fps},scale={width}:-2",
                    "-q:v", str(quality), os.path.join(out_dir, "f_%04d.jpg")], check=True, timeout=180)
    return len([f for f in os.listdir(out_dir) if f.endswith(".jpg")])


def contact_sheet(frames_dir: str, count: int, out_path: str, n: int = 6) -> str:
    from PIL import Image
    picks = sorted({min(count, max(1, round(1 + i * (count - 1) / (n - 1)))) for i in range(n)})
    ims = [Image.open(os.path.join(frames_dir, f"f_{k:04d}.jpg")).convert("RGB").resize((240, 427)) for k in picks]
    cols = min(3, len(ims)); rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (240 * cols, 427 * rows), "black")
    for i, im in enumerate(ims):
        sheet.paste(im, (240 * (i % cols), 427 * (i // cols)))
    sheet.save(out_path, quality=85)
    return out_path


def _reusable(prior: Optional[Dict[str, Any]], key: str, assets_dir: str) -> bool:
    c = (prior or {}).get("clip")
    return bool(c and c.get("key") == key and os.path.isdir(os.path.join(assets_dir, c["dir"])) and c.get("count"))


def _raw_path(assets_dir: str, key: str) -> str:
    return os.path.join(assets_dir, "clips_raw", hashlib.sha1(key.encode()).hexdigest()[:20] + ".mp4")


def estimate_usd(count: int) -> float:
    """What `count` clips are expected to cost: the reserved length times the configured price per second (the ledger reserves the same amount)."""
    cfg = style.cfg()["clips"]
    return round(count * video_config()["models"][video_config()["default_model"]]["price_per_second_usd"] * float(cfg["reserve_seconds"]), 4)


def produce_clips(shots: List[Any], results: Dict[int, Dict[str, Any]], beats: List[Dict[str, Any]], gateway: MediaGateway, assets_dir: str,
                  judge: Optional[Callable] = None, cache: Any = None, prior: Optional[Dict[int, Dict[str, Any]]] = None,
                  on_result: Optional[Callable] = None, sleep: Callable[[float], None] = None, style_note: str = "", retry_rejected: bool = False, fresh: bool = False) -> Dict[int, Dict[str, Any]]:
    """Adds results[beat]["clip"] (frames dir, count, fps, seconds, score, cost) for each beat that got a clip, or results[beat]["clip_note"] saying why not.
    Returns the same dict. Only beats whose shot has `clip_motion` and whose still is generated and accepted are tried.

    A paid clip is never paid for twice: the returned video is saved before anything else touches it, a rerun picks up from the last
    finished step (frames, then review), a clip the reviewer rejected is not regenerated unless `retry_rejected` is set, and a failed call is not retried automatically."""
    import time
    sleep = sleep or time.sleep
    cfg = style.cfg()["clips"]; judge = judge or default_clip_judge
    narr = {b["beat"]: b["text"] for b in beats}
    model = video_config()["default_model"]
    planned = [s for s in shots if getattr(s, "clip_motion", None) and results.get(s.beat)]
    problems = clip_prompt.preflight(gateway, len(planned))
    if problems:   # nothing was spent; every planned beat keeps its still and says why
        for shot in planned:
            r = results[shot.beat]
            for stale in ("clip", "clip_note", "clip_rejected"):
                r.pop(stale, None)
            r["clip_note"] = "kept the still: " + "; ".join(problems)
            if on_result:
                on_result(shot.beat, r)
        return results
    state = {"made": 0, "stop": False, "fresh": fresh}   # fresh: ignore a saved video and ask the model for a new take
    for shot in planned:
        r = results[shot.beat]
        for stale in ("clip", "clip_note", "clip_rejected"):
            r.pop(stale, None)   # a result kept from an earlier run is judged again below; its clip is reused only through `prior`
        try:
            _one_clip(shot, r, narr.get(shot.beat, ""), gateway, assets_dir, cfg, model, judge, cache, (prior or {}).get(shot.beat), on_result, sleep, style_note, retry_rejected, state)
        except Exception as e:   # whatever goes wrong, the beat keeps its still; the saved raw clip (if any) is reused next run
            r.pop("clip", None); r["clip_note"] = f"kept the still: clip step failed ({type(e).__name__}: {str(e)[:80]})"
            if on_result:
                on_result(shot.beat, r)
    return results


def _one_clip(shot, r, narration, gateway, assets_dir, cfg, model, judge, cache, prior, on_result, sleep, style_note, retry_rejected, state) -> None:
    def done(note: str = "") -> None:
        if note:
            r["clip_note"] = note
        if on_result:
            on_result(shot.beat, r)
    if r.get("source") != "generated" or not r.get("src") or r.get("shared_with"):
        return done("kept the still: only an accepted generated still becomes a clip")
    if r.get("score") is not None and r["score"] < cfg["min_still_score"]:
        return done(f"kept the still: scored {r['score']}/10, too weak to animate")
    still_path = os.path.join(assets_dir, r["src"])
    try:
        still_bytes = open(still_path, "rb").read()
    except OSError:
        return done("kept the still: file missing")
    key = clip_key(still_bytes, shot.clip_motion, getattr(shot, "clip_ambient", None) or "", getattr(shot, "clip_camera", None) or "")
    if _reusable(prior, key, assets_dir):   # finished and accepted in an earlier run
        r["clip"] = {**prior["clip"], "cost_usd": 0.0, "kept": True}; state["made"] += 1
        return done()
    rej = (prior or {}).get("clip_rejected")
    if rej and rej.get("key") == key and not retry_rejected:   # judged bad before; generating the same thing again would pay for the same gamble
        r["clip_rejected"] = rej
        return done(f"kept the still: the clip from the earlier run scored {rej['score']}/10 ({'; '.join(rej['issues'])}); not paid for again, retry it explicitly to regenerate")
    raw = _raw_path(assets_dir, key); cost_before = gateway.ledger.spent; cached = False; mp4: Optional[bytes] = None; resumed = False; calib: Dict[str, Any] = {}
    hit = cache.get(model, key) if cache else None
    if hit:
        mp4, cached = hit["data"], True
        gateway.ledger.note_free("video", model, f"beat {shot.beat}", from_cache=True)
    elif os.path.exists(raw) and not state["fresh"]:   # paid for in an earlier run that stopped before the frames or the review finished
        mp4, resumed = open(raw, "rb").read(), True
        gateway.ledger.note_free("video", model, f"beat {shot.beat}", from_checkpoint=True)
    else:
        if state["stop"] or state["made"] >= int(cfg["max_clips_per_reel"]):
            return done("kept the still: " + ("clip generation stopped for the rest of the reel" if state["stop"] else "clip limit reached"))
        req = ClipRequest(image=still_bytes, image_mime="image/png" if r["src"].endswith(".png") else "image/jpeg",
                          prompt=build_prompt(shot.clip_motion, shot.shot_type, getattr(shot, "clip_camera", None), getattr(shot, "clip_ambient", None), style_note),
                          label=f"clip beat {shot.beat}")
        tries = 0
        calib["reserved_usd"] = round(gateway.clip_provider.estimate(req), 4)   # what was held back, against what the clip really cost (below)
        while mp4 is None:
            try:
                res = gateway.generate_clip(req)
                mp4 = res.data
                calib["returned_seconds"] = round(res.seconds, 2)
                os.makedirs(os.path.dirname(raw), exist_ok=True)
                with open(raw, "wb") as f:   # saved the moment it exists: nothing after this point can make it be paid for again
                    f.write(mp4)
                if res.seconds and hasattr(gateway.clip_provider, "reserve_seconds"):
                    gateway.clip_provider.reserve_seconds = res.seconds   # later reservations use the length the model really returns
            except BudgetExceeded as e:
                state["stop"] = True
                return done(f"kept the still: spend cap reached ({e})")
            except ProviderError as e:
                tries += 1
                if e.retryable and tries <= int(cfg["auto_retries"]) and e.status not in cfg["stop_on_status"]:
                    sleep(3.0); continue
                state["stop"] = e.status in cfg["stop_on_status"]
                return done(f"kept the still: clip failed ({e})" + (" (clip generation stopped for the rest of the reel)" if state["stop"] else ""))
    name = f"clip_{shot.beat}"
    mp4_path = os.path.join(assets_dir, name + ".mp4")
    with open(mp4_path, "wb") as f:
        f.write(mp4)
    try:
        count = extract_frames(mp4_path, os.path.join(assets_dir, name), int(cfg["fps"]), int(cfg["frame_width"]), float(cfg["max_clip_seconds"]), int(cfg["frame_quality"]))
    except Exception as e:
        return done(f"kept the still: could not read the clip ({str(e)[:80]}); the video is saved and will not be paid for again")
    if count < 2:
        return done("kept the still: the clip had no usable frames; the video is saved and will not be paid for again")
    check = None
    if cfg["motion_check"]["enabled"]:
        try:
            check = clip_motion.analyze(mp4_path)
        except Exception:
            check = None   # the free check is a bonus; if it cannot run, the reviewer still decides
    if check and check["problems"]:   # a cut or a frozen clip is certain without asking a paid reviewer
        r["clip_rejected"] = {"key": key, "score": 0, "issues": check["problems"], "cost_usd": round(gateway.ledger.spent - cost_before, 6), "free_check": True}
        shutil.rmtree(os.path.join(assets_dir, name), ignore_errors=True)
        return done(f"kept the still: clip failed the free motion check ({'; '.join(check['problems'])})")
    try:
        verdict = judge(contact_sheet(os.path.join(assets_dir, name), count, os.path.join(assets_dir, name + "_sheet.jpg")), narration, shot.clip_motion)
    except Exception as e:
        verdict = {"score": None, "issues": [f"clip review unavailable ({str(e)[:80]})"]}
    if verdict["score"] is not None and verdict["score"] < cfg["min_score"]:
        r["clip_rejected"] = {"key": key, "score": verdict["score"], "issues": verdict["issues"], "cost_usd": round(gateway.ledger.spent - cost_before, 6)}
        shutil.rmtree(os.path.join(assets_dir, name), ignore_errors=True)
        return done(f"kept the still: clip scored {verdict['score']}/10 ({'; '.join(verdict['issues'])})")
    if cache and not cached and (verdict["score"] is not None):
        cache.put(model, key, mp4, "video/mp4", verdict["score"])
    r["clip"] = {"key": key, "dir": name, "count": count, "fps": int(cfg["fps"]), "seconds": round(count / int(cfg["fps"]), 2), "score": verdict["score"],
                 "issues": verdict["issues"], "cached": cached, "resumed": resumed, "cost_usd": round(gateway.ledger.spent - cost_before, 6), **calib}
    state["made"] += 1
    done()
