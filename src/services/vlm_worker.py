"""Runs inside models/vlm/venv (Python 3.12, mlx-vlm): reads one JSON job on stdin, answers each item with the local vision model.
Job: {"model": dir, "max_tokens": n, "items": [{"images": [path, ...], "prompt": text}]}. Prints {"answers": [text, ...]}.
The model is loaded once per job, so a whole reel's frames cost one load. Never imported by the studio itself.
"""
import json
import sys


def main():
    job = json.loads(sys.stdin.read())
    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template
    model, processor = load(job["model"])
    config = getattr(model, "config", None)
    out = []
    for it in job["items"]:
        imgs = it.get("images") or []
        prompt = apply_chat_template(processor, config, it["prompt"], num_images=len(imgs))
        r = generate(model, processor, prompt, image=imgs or None, max_tokens=int(job.get("max_tokens", 400)), temperature=0.0, verbose=False)
        out.append(getattr(r, "text", r) if not isinstance(r, str) else r)
    sys.stdout.write(json.dumps({"answers": out}))


if __name__ == "__main__":
    main()
