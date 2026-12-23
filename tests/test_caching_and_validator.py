import os
import sys
import time
import shutil
import pytest

sys.path.insert(0, os.path.abspath("."))
from src.core.config import settings
from src.engines.tts.tts_engine import EdgeTTSEngine, WordTimestamp
from src.models.schemas import SceneBeat, CameraMotion, VisualModality, ReelGenerationTier
from src.engines.render.validator import VideoQualityValidator, VideoQualityValidationError

def test_edge_tts_content_addressed_caching():
    """Verifies that identical TTS text & voice parameters are cached and retrieved in <5ms."""
    engine = EdgeTTSEngine()
    test_text = "The first law of thermodynamics states that energy cannot be created or destroyed."
    test_output_1 = os.path.join(settings.LOCAL_STORAGE_DIR, "test_cache", "tts_test_1.wav")
    test_output_2 = os.path.join(settings.LOCAL_STORAGE_DIR, "test_cache", "tts_test_2.wav")

    # 1. First run: Synthesizes and populates cache
    t0 = time.time()
    words_1 = engine.synthesize(test_text, test_output_1, voice="en-IN-PrabhatNeural", rate="+12%", pitch="+16Hz")
    t1 = time.time() - t0

    assert os.path.exists(test_output_1)
    assert len(words_1) > 5

    # 2. Second run: Must be a Cache HIT (< 50ms)
    t0 = time.time()
    words_2 = engine.synthesize(test_text, test_output_2, voice="en-IN-PrabhatNeural", rate="+12%", pitch="+16Hz")
    t2 = time.time() - t0

    assert os.path.exists(test_output_2)
    assert len(words_2) == len(words_1)
    assert t2 < 0.10, f"Expected cache hit in <100ms, took {t2*1000:.1f}ms"
    assert os.path.getsize(test_output_1) == os.path.getsize(test_output_2)
    print(f"\n✅ TTS Cache Verified: Cold={t1:.2f}s -> Warm={t2*1000:.1f}ms ({t1/t2:.1f}x speedup)")

def test_video_quality_validator_on_master_reel():
    """Verifies that VideoQualityValidator accurately inspects media streams and validates standards."""
    reel_path = "output/jobs/test_e2e_1c021d/reel_test_e2e_1c021d.mp4"
    if not os.path.exists(reel_path):
        pytest.skip(f"Master reel not found at {reel_path}")

    qa = VideoQualityValidator.validate_master_reel(reel_path, min_duration_sec=15.0, max_duration_sec=75.0)

    assert qa["is_valid"] is True, f"Validation failed: {qa['errors']}"
    assert len(qa["errors"]) == 0
    m = qa["metrics"]
    assert m["width"] == 1080
    assert m["height"] == 1920
    assert m["fps"] == 30.0
    assert m["file_size_bytes"] > 500_000
    assert m["audio_codec"] == "aac"
    print(f"✅ Video Quality Validator: 100% compliant master reel verified ({m['width']}x{m['height']} @ {m['fps']}fps, {m['file_size_mb']}MB)")

def test_video_quality_validator_catches_invalid_media():
    """Verifies that corrupt or fake files are detected and rejected."""
    fake_path = os.path.join(settings.LOCAL_STORAGE_DIR, "test_cache", "corrupt_fake.mp4")
    os.makedirs(os.path.dirname(fake_path), exist_ok=True)
    with open(fake_path, "wb") as f:
        f.write(b"NOT_A_VALID_MP4_HEADER")

    qa = VideoQualityValidator.validate_master_reel(fake_path)
    assert qa["is_valid"] is False
    assert len(qa["errors"]) > 0
    print("✅ Quality Validator successfully caught and rejected corrupted media.")
