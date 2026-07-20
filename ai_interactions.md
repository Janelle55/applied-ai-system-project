# AI Interactions Log

> **Stretch features only.** Only fill in the sections that apply to stretch features you attempted. If you did not attempt a stretch feature, leave its section blank or delete it. This file is not required for the core project.

---

## Agentic Workflow (SF8)

> Document your experience using an AI agent (e.g., Cursor Agent, Claude, Copilot) to make multi-step changes autonomously.

**What task did you give the agent?**

I asked the agent to implement the four optional extensions as one coherent system:
add advanced song features to the dataset and scoring (Challenge 1), add switchable
scoring modes (Challenge 2), add a diversity/fairness penalty (Challenge 3), and
render a formatted results table that shows the reasons behind each score
(Challenge 4).

**Prompts used:**

- *"Add 5+ complex attributes to the dataset (popularity 0–100, release decade,
  detailed mood tags, language, explicit flag) and update both `data/songs.csv` and
  the scoring logic in `src/recommender.py` so the score accounts for them. Keep the
  starter tests passing."*
- *"Build multiple ranking strategies (balanced / genre-first / mood-first /
  energy-focused) that a user can switch between in `main.py`. Suggest a modular
  design pattern so adding a mode is easy."*
- *"Add a diversity penalty: lower a song's score if a song from the same artist
  (and, more mildly, the same genre) is already in the top results. Explain the
  penalty in the output."*
- *"Improve the terminal output using a library like `tabulate` (or ASCII if it
  isn't installed). The table must include the reasons for each score."*

**What did the agent generate or change?**

- `data/songs.csv` — added five columns: `popularity`, `release_decade`,
  `mood_tags` (pipe-separated), `language`, `explicit`.
- `src/recommender.py` — added the new `Song`/`UserProfile` fields (with defaults),
  a `ScoringWeights` dataclass + a `STRATEGIES` dict (the Strategy pattern), four
  new opt-in scoring rules (mood-tag overlap, decade match, popularity preference,
  explicit-content penalty), a greedy `_apply_diversity()` re-ranker, and threaded a
  `strategy=` parameter through `score_song`, `recommend_songs`, and `Recommender`.
- `src/main.py` — command-line mode selection (`py src/main.py mood-first`), a
  `tabulate`/ASCII table renderer that wraps the reasons into a "Why it was picked"
  column, and four demo sections (core profiles, mode comparison, advanced-feature
  profile, diversity off-vs-on).
- `requirements.txt` — added `tabulate`.

**What did you verify or fix manually?**

- **Backward compatibility / tests.** I made sure every new field has a default and
  that the new scoring rules are *opt-in*, so the two starter tests
  (`tests/test_recommender.py`) still pass and the "balanced" mode reproduces the
  original scores exactly. Confirmed with `py -m pytest -q` (2 passed).
- **Score scale.** I noticed the advanced-feature profile now scores *above 5.0*
  (e.g. Sunrise City = 6.74) because the new rules add points on top of the original
  0–5 recipe. This is expected — the "/5.00" cap only describes the four base rules —
  but I verified it's intentional and not a bug.
- **Diversity math.** I ran diversity OFF vs ON for a lofi listener and confirmed the
  penalties actually apply (LoRoom's second track and same-genre lofi tracks get
  `-0.6`/`-0.3`) and that a strong enough song still survives the penalty.
- **Environment quirks.** On this machine the command is `py`, not `python`, and
  `tabulate` wasn't installed at first, so I confirmed the ASCII fallback path exists
  before installing the library.

---

## Design Pattern (SF10)

> Document how AI helped you choose or implement a design pattern.

**Which design pattern did you use?**

The **Strategy pattern** — each scoring "mode" is an interchangeable strategy that
decides how much every signal is worth.

**How did AI help you brainstorm or implement it?**

I asked the agent for a *modular* way to support several ranking modes without
copy-pasting the scoring function. It suggested the Strategy pattern and, instead of
a class hierarchy of strategy subclasses (which felt heavy for four sets of numbers),
recommended a lightweight, data-driven version: represent each strategy as a small
`ScoringWeights` data object and look it up by name. This keeps one scoring function
and makes the "strategy" pure data, so adding a new mode is a single dictionary
entry rather than a new class.

**How does the pattern appear in your final code?**

In `src/recommender.py`:

- `ScoringWeights` (a `@dataclass`) is the strategy interface — the bundle of weights.
- `STRATEGIES = {"balanced": ..., "genre-first": ..., "mood-first": ...,
  "energy-focused": ...}` is the registry of concrete strategies.
- `_score_features(..., weights=...)` is the context that consumes whichever strategy
  is selected; `score_song` / `recommend_songs` / `Recommender.recommend` all take a
  `strategy=` argument and resolve it via `get_weights()`.
- `src/main.py` picks the strategy from the command line and can render the *same*
  listener under all four strategies to show how the mode changes the ranking.
