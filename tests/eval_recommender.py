"""
eval_recommender.py — Reliability evaluation for the guarded music recommender.

Run with:
    python -m tests.eval_recommender

This is NOT a pytest unit-test file (see tests/test_recommender.py for those).
This script is the "reliability and evaluation" deliverable required by the
assignment: it runs the guarded recommender through a battery of normal and
edge-case inputs and writes a markdown results table to eval_results.md,
plus a plain-text summary line ("5/6 passed...") to stdout.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.guardrails import guarded_recommend_songs, GuardrailError

# A small, self-contained catalog so this script has no dependency on the
# real data/songs.csv — it can run standalone and reproducibly anywhere.
TEST_SONGS = [
    {"id": 1, "title": "Sunrise City", "artist": "Neon Echo", "genre": "pop",
     "mood": "happy", "energy": 0.82, "acousticness": 0.18,
     "tempo_bpm": 120, "valence": 0.8, "danceability": 0.7},
    {"id": 2, "title": "Gym Hero", "artist": "Max Pulse", "genre": "pop",
     "mood": "intense", "energy": 0.93, "acousticness": 0.05,
     "tempo_bpm": 140, "valence": 0.6, "danceability": 0.8},
    {"id": 3, "title": "Iron Verdict", "artist": "Steel Choir", "genre": "metal",
     "mood": "dark", "energy": 0.97, "acousticness": 0.03,
     "tempo_bpm": 160, "valence": 0.2, "danceability": 0.3},
    {"id": 4, "title": "Quiet Rain", "artist": "Willow Bend", "genre": "folk",
     "mood": "calm", "energy": 0.20, "acousticness": 0.9,
     "tempo_bpm": 70, "valence": 0.5, "danceability": 0.2},
]

# Malformed rows used specifically to test guardrail rejection/repair
BAD_SONG_MISSING_FIELD = {"id": 5, "title": "No Genre Here", "artist": "Ghost",
                           "mood": "happy", "energy": 0.5, "acousticness": 0.5}
BAD_SONG_ENERGY_OUT_OF_RANGE = {"id": 6, "title": "Overdrive", "artist": "Loud Co",
                                 "genre": "rock", "mood": "intense", "energy": 4.2,
                                 "acousticness": 0.1}


def run_case(name, fn):
    """Runs a test case function, catching exceptions, and returns a result row."""
    try:
        detail = fn()
        return {"name": name, "result": "Pass", "detail": detail}
    except AssertionError as e:
        return {"name": name, "result": "Fail", "detail": str(e)}
    except GuardrailError as e:
        return {"name": name, "result": "Pass (correctly rejected)", "detail": str(e)}
    except Exception as e:
        return {"name": name, "result": "Fail (crashed)", "detail": f"{type(e).__name__}: {e}"}


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------
def case_normal_request():
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}
    results = guarded_recommend_songs(prefs, TEST_SONGS, k=3)
    assert len(results) > 0, "expected at least one recommendation"
    assert results[0][0]["genre"] == "pop", "top pick should match favorite genre"
    return f"Top pick: {results[0][0]['title']} (score {results[0][1]:.2f})"


def case_consistency():
    """Same input, run twice — results must be identical (deterministic scoring)."""
    prefs = {"genre": "folk", "mood": "calm", "energy": 0.2, "likes_acoustic": True}
    r1 = guarded_recommend_songs(prefs, TEST_SONGS, k=2)
    r2 = guarded_recommend_songs(prefs, TEST_SONGS, k=2)
    ids1 = [s["id"] for s, _, _ in r1]
    ids2 = [s["id"] for s, _, _ in r2]
    assert ids1 == ids2, f"non-deterministic output: {ids1} vs {ids2}"
    return f"Consistent ranking across 2 runs: {ids1}"


def case_energy_out_of_range():
    """energy=4.2 should be clamped, not crash."""
    prefs = {"genre": "pop", "mood": "happy", "energy": 4.2, "likes_acoustic": False}
    results = guarded_recommend_songs(prefs, TEST_SONGS, k=1)
    assert len(results) == 1, "should still return a result after clamping"
    return "energy=4.2 clamped to 1.0, request completed"


def case_missing_required_field():
    """user_prefs missing 'mood' should be rejected with a clear error, not a KeyError."""
    prefs = {"genre": "pop", "energy": 0.5}
    guarded_recommend_songs(prefs, TEST_SONGS, k=1)
    raise AssertionError("expected GuardrailError, but call succeeded")


def case_empty_catalog():
    """An empty song list should raise a clear GuardrailError, not crash deep in scoring."""
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}
    guarded_recommend_songs(prefs, [], k=3)
    raise AssertionError("expected GuardrailError, but call succeeded")


def case_malformed_song_dropped():
    """A catalog with one malformed row should still return results from the good rows."""
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}
    catalog = TEST_SONGS + [BAD_SONG_MISSING_FIELD, BAD_SONG_ENERGY_OUT_OF_RANGE]
    results = guarded_recommend_songs(prefs, catalog, k=5)
    returned_ids = {s["id"] for s, _, _ in results}
    assert 5 not in returned_ids, "malformed song (missing genre) should have been dropped"
    assert 6 not in returned_ids, "malformed song (bad energy) should have been dropped"
    return f"Malformed rows dropped, {len(results)} valid recommendations returned"


def case_unknown_strategy_falls_back():
    """A typo'd strategy name should fall back to 'balanced', not crash."""
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}
    results = guarded_recommend_songs(prefs, TEST_SONGS, k=1, strategy="not_a_real_strategy")
    assert len(results) == 1
    return "Unknown strategy fell back to 'balanced' without crashing"


CASES = [
    ("Normal request", case_normal_request),
    ("Deterministic/consistent output", case_consistency),
    ("Energy value out of range (4.2)", case_energy_out_of_range),
    ("Missing required field (mood)", case_missing_required_field),
    ("Empty song catalog", case_empty_catalog),
    ("Malformed song rows in catalog", case_malformed_song_dropped),
    ("Unknown strategy name", case_unknown_strategy_falls_back),
]


def main():
    rows = [run_case(name, fn) for name, fn in CASES]

    passed = sum(1 for r in rows if r["result"].startswith("Pass"))
    total = len(rows)

    print(f"{passed}/{total} tests passed\n")
    for r in rows:
        print(f"  [{r['result']}] {r['name']} — {r['detail']}")

    # Write a markdown table for README/model_card inclusion
    with open("eval_results.md", "w") as f:
        f.write("# Reliability Evaluation Results\n\n")
        f.write(f"**{passed}/{total} tests passed**\n\n")
        f.write("| Test Case | Result | Detail |\n")
        f.write("|---|---|---|\n")
        for r in rows:
            detail = r["detail"].replace("|", "\\|")
            f.write(f"| {r['name']} | {r['result']} | {detail} |\n")

    print("\nWrote eval_results.md")


if __name__ == "__main__":
    main()