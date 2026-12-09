"""Builds a finished reel from generated footage and a beat script: python scripts/assemble_reel.py spec.json out.mp4"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.services.ultra.assemble import assemble_reel

spec = json.load(open(sys.argv[1]))
out = sys.argv[2]
print(assemble_reel(spec, out, os.path.splitext(out)[0] + "_work"))
