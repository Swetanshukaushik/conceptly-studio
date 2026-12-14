"""One place to report an error the code deliberately survives (a fallback), so it is never silent.

    except Exception as e:
        swallowed("audio_mixer.mix", e)   # prints one line and appends to output/logs/swallowed.log
"""
import datetime
import os
import traceback

_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "output", "logs", "swallowed.log")


def swallowed(where: str, e: BaseException) -> None:
    msg = f"{type(e).__name__}: {str(e)[:300]}"
    print(f"⚠️ {where}: {msg} (continuing with a fallback)")
    try:
        os.makedirs(os.path.dirname(_LOG), exist_ok=True)
        with open(_LOG, "a", encoding="utf-8") as f:
            tb = "".join(traceback.format_exception(type(e), e, e.__traceback__, limit=4))
            f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {where} {msg}\n{tb}\n")
    except Exception:
        pass   # logging must never break the caller
