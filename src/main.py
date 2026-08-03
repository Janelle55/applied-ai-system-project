"""
Command line runner for the Music Recommender Simulation.

This runner shows off the optional extensions:
  * Challenge 1 — advanced song features (popularity, decade, mood tags, etc.)
  * Challenge 2 — switchable scoring modes (balanced / genre-first / mood-first /
    energy-focused). Pick one on the command line:  py src/main.py mood-first
  * Challenge 3 — a diversity penalty that limits repeat artists/genres
  * Challenge 4 — a formatted results table that includes the reasons per score
"""

import sys
import textwrap
from pathlib import Path

from recommender import STRATEGIES, DEFAULT_STRATEGY, load_songs
from guardrails import guarded_recommend_songs

# Challenge 4: use tabulate if it's installed, otherwise fall back to plain ASCII.
try:
    from tabulate import tabulate
    HAVE_TABULATE = True
except ImportError:  # pragma: no cover - depends on the environment
    HAVE_TABULATE = False

# Resolve the CSV relative to this file so the app works from any directory.
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "songs.csv"

REASON_WIDTH = 46  # how wide the "Why it was picked" column wraps


# Three distinct "normal" listeners used for the core showcase.
CORE_PROFILES = {
    "High-Energy Pop": {
        "genre": "pop", "mood": "happy", "energy": 0.9, "likes_acoustic": False,
    },
    "Chill Lofi": {
        "genre": "lofi", "mood": "chill", "energy": 0.35, "likes_acoustic": True,
    },
    "Deep Intense Rock": {
        "genre": "rock", "mood": "intense", "energy": 0.9, "likes_acoustic": False,
    },
}


def _wrap_reasons(explanation: str) -> str:
    """Wrap the comma-separated reasons into a narrow, readable block."""
    bullets = [f"• {reason}" for reason in explanation.split(", ")]
    lines = []
    for bullet in bullets:
        lines.extend(textwrap.wrap(bullet, width=REASON_WIDTH, subsequent_indent="  "))
    return "\n".join(lines)


def render_table(recommendations: list) -> str:
    """Challenge 4: render recommendations as a table that includes the reasons."""
    headers = ["#", "Song", "Artist", "Genre / Mood", "Score", "Why it was picked"]
    rows = []
    for rank, (song, score, explanation) in enumerate(recommendations, start=1):
        rows.append([
            rank,
            song["title"],
            song["artist"],
            f"{song['genre']} / {song['mood']}",
            f"{score:.2f}",
            _wrap_reasons(explanation),
        ])

    if HAVE_TABULATE:
        return tabulate(rows, headers=headers, tablefmt="grid")
    return _ascii_table(headers, rows)


def _ascii_table(headers: list, rows: list) -> str:
    """Minimal grid table so the app still works without the tabulate library."""
    columns = list(zip(*([headers] + [[str(c) for c in row] for row in rows])))
    widths = [max(len(line) for cell in col for line in str(cell).split("\n")) for col in columns]

    def sep() -> str:
        return "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def fmt(cells: list) -> str:
        # Cells may contain newlines; expand each into stacked physical lines.
        stacks = [str(cell).split("\n") for cell in cells]
        height = max(len(s) for s in stacks)
        out = []
        for line_i in range(height):
            parts = []
            for col_i, stack in enumerate(stacks):
                text = stack[line_i] if line_i < len(stack) else ""
                parts.append(" " + text.ljust(widths[col_i]) + " ")
            out.append("|" + "|".join(parts) + "|")
        return "\n".join(out)

    lines = [sep(), fmt(headers), sep()]
    for row in rows:
        lines.append(fmt(row))
        lines.append(sep())
    return "\n".join(lines)


def show(title: str, prefs: dict, songs: list, strategy: str, k: int = 5, diversity: bool = True) -> None:
    """Score one profile and print its results as a table."""
    profile = ", ".join(f"{key}={value}" for key, value in prefs.items()) or "(none)"
    recs = guarded_recommend_songs(prefs, songs, k=k, strategy=strategy, diversity=diversity)  # <-- changed
    print(f"\n▶ {title}")
    print(f"  mode={strategy} | diversity={'on' if diversity else 'off'} | profile: {profile}")
    print(render_table(recs))


def banner(text: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def main() -> None:
    # Challenge 2: choose the scoring mode from the command line.
    strategy = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_STRATEGY
    if strategy not in STRATEGIES:
        print(f"Unknown mode '{strategy}'. Choose one of: {', '.join(STRATEGIES)}")
        sys.exit(1)

    songs = load_songs(str(DATA_PATH))

    # 1) Core profiles under the selected mode (Challenge 4 table).
    banner(f"CORE PROFILES  —  mode: {strategy}")
    for name, prefs in CORE_PROFILES.items():
        show(name, prefs, songs, strategy, k=5)

    # 2) Challenge 2 showcase: the SAME profile under every mode.
    banner("MODE COMPARISON  —  one listener, four strategies")
    compare = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}
    for mode in STRATEGIES:
        show(f"'Happy Pop' listener", compare, songs, mode, k=3)

    # 3) Challenge 1 showcase: a profile that uses the advanced features.
    banner("ADVANCED FEATURES  —  decade + mood tags + popularity + no-explicit")
    advanced = {
        "genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False,
        "decade": 2020, "mood_tags": ["euphoric", "upbeat"],
        "popularity": "popular", "avoid_explicit": True,
    }
    show("Retro-free chart chaser", advanced, songs, strategy, k=5)

    # 4) Challenge 3 showcase: diversity off vs on for an artist that repeats.
    banner("DIVERSITY PENALTY  —  same profile, penalty off then on")
    dup = {"genre": "lofi", "mood": "chill", "energy": 0.4, "likes_acoustic": True}
    show("Lofi fan (diversity OFF)", dup, songs, strategy, k=5, diversity=False)
    show("Lofi fan (diversity ON)", dup, songs, strategy, k=5, diversity=True)


if __name__ == "__main__":
    main()
