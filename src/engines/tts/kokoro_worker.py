"""Runs inside the isolated Kokoro environment (models/kokoro/venv): reads one JSON job on stdin, writes the wav, prints {"duration": s}."""
import json
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

job = json.load(sys.stdin)
samples, rate = Kokoro(job["model"], job["voices"]).create(job["text"], voice=job["voice"], speed=job["speed"], lang=job["lang"])
sf.write(job["out"], samples, rate)
print(json.dumps({"duration": len(samples) / rate}))
