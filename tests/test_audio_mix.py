import os
import struct
import wave

from src.engines.render.audio_mixer import AudioMixer


def test_mix_speech_and_bgm_makes_a_mixed_file(tmp_path):
    speech = tmp_path / "speech.wav"
    with wave.open(str(speech), "wb") as w:   # one second of a quiet tone
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(b"".join(struct.pack("<h", int(3000 * ((i // 40) % 2 * 2 - 1))) for i in range(24000)))
    out = tmp_path / "mixed.wav"
    AudioMixer.mix_speech_and_bgm(str(speech), str(out))
    assert out.exists() and os.path.getsize(out) > 1000
