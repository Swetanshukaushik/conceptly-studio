"""Mirror and verify the app's live catalog index.

  venv/bin/python scripts/sync_catalog.py                                   read the live catalog, write docs/LIVE_CATALOG.md + output/live_catalog.json
  venv/bin/python scripts/sync_catalog.py --expect output/class6_app_bundle.json
                                                                            also fail (exit 1) unless every topic in that bundle is in the catalog
  ... --refresh --wait 120                                                  first ask the backend to rebuild (needs CATALOG_ADMIN_TOKEN), then wait up to 120 s for the topics to appear

Read-only against the app: it only calls GET /catalog and, with --refresh, POST /catalog/refresh. See Conceptly/CATALOG_INDEX.md.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services import catalog_sync  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect", help="bundle JSON (output/class6_app_bundle.json) whose topics must all be live")
    ap.add_argument("--refresh", action="store_true", help="ask the backend to rebuild its index first (needs CATALOG_ADMIN_TOKEN)")
    ap.add_argument("--wait", type=float, default=0, help="seconds to keep polling for the expected topics to appear")
    ap.add_argument("--no-write", action="store_true", help="do not write docs/LIVE_CATALOG.md and output/live_catalog.json")
    a = ap.parse_args()
    expected = catalog_sync.expected_from_bundle(a.expect) if a.expect else None
    print(f"catalog: {catalog_sync.base_url()}/catalog")
    res = catalog_sync.sync(expected, wait_sec=a.wait, refresh=a.refresh, write=not a.no_write)
    if a.refresh:
        print("refresh:", {True: "backend rebuilt its index", False: "backend refused or was unreachable", None: "skipped (CATALOG_ADMIN_TOKEN not set; the backend catches up on its own within ~15 s)"}[res.refreshed])
    if res.version:
        s = res.stats
        print(f"live catalog {res.version}: {s.get('courses')} course(s), {s.get('chapters')} chapters, {s.get('topics')} topics, {s.get('reels')} reels, {s.get('quizQuestions')} quiz questions")
        print(f"hidden (no playable video): {res.hidden}")
        if not a.no_write:
            print("wrote", os.path.relpath(catalog_sync.DEFAULT_MD_PATH), "and", os.path.relpath(catalog_sync.DEFAULT_JSON_PATH))
    if expected is not None:
        print(f"expected {len(expected)} topic(s): {'all live' if res.ok else str(len(res.problems)) + ' problem(s)'} (waited {res.waited_sec:.0f}s)")
    for p in res.problems[:20]:
        print("  -", p)
    if len(res.problems) > 20:
        print(f"  ... and {len(res.problems) - 20} more")
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
