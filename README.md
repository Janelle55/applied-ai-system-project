# 🎵 Music Recommender Simulation

## Base Project

This project extends the Module 3 Music Recommender Simulation from CodePath
AI110 — a content-based recommender that scores songs 0–5 against a user's
taste profile using a weighted rule system (genre, mood, energy, acousticness).
The original version had no input validation, no output sanity checks, and no
way to verify the scoring logic behaved consistently — a malformed user
profile or a bad CSV row could crash the app or silently produce a nonsense
recommendation with no way to catch it.

## Project Summary

In this project I built and explained a small music recommender system, then
extended it with a reliability and guardrail layer that sits directly in the
request path. Every recommendation the app produces is now validated on the
way in and the way out, with every guardrail decision logged, so the system
fails safely and explains itself when something goes wrong instead of
crashing or returning silently bad results.

My goals were to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what my system gets right and wrong
- Reflect on how this mirrors real world AI recommenders
- Add guardrails and an eval script so the system can prove it's reliable, not just seem like it is

---

## How The System Works

From what I researched, apps like Spotify and YouTube guess what I'll like next
in two main ways. One way is looking at what other people with similar taste
listened to (collaborative filtering). The other way is looking at what a song is
actually like: its genre, mood, tempo, and sound (content-based filtering). Real
apps mix both of these together in big machine learning models and also pay
attention to things like the time of day or what I just skipped.

My version only does the second one, content-based filtering, and keeps it small
on purpose. It takes a user's taste profile and compares it to the features of
each song to score how well they match. What I care about most is that my
recommender is **simple and easy to explain**. I want to be able to say exactly
why a song was picked ("it's close to your target energy and the same genre")
instead of it being a black box, so I'm using a tiny catalog where I can check
the logic myself.

### Features used in the simulation

**`Song` objects store:** `id`, `title`, `artist`, `genre`, `mood`, `energy`,
`tempo_bpm`, `valence`, `danceability`, `acousticness`.

**`UserProfile` objects store:** `favorite_genre`, `favorite_mood`,
`target_energy`, `likes_acoustic`.

Because the `UserProfile` only expresses preferences for genre, mood, energy, and
acousticness, the scoring rule uses **these four features**:

| Feature | Type | How it's scored |
| --- | --- | --- |
| `genre` | categorical | bonus points when the song's genre matches `favorite_genre` |
| `mood` | categorical | smaller bonus when the song's mood matches `favorite_mood` |
| `energy` | numeric (0–1) | reward closeness to `target_energy` (e.g. `1 - abs(energy - target_energy)`) |
| `acousticness` | numeric (0–1) | reward high acousticness when `likes_acoustic` is true |

The other `Song` attributes (`tempo_bpm`, `valence`, `danceability`, `title`,
`artist`) are stored but **not yet used** in scoring — they're available for
future experiments.

### How a score is computed

For each song I add up the points from the features above into one number. I gave
genre more weight than mood, because genre feels like a stronger and more unique
signal, while mood kind of overlaps with the energy value anyway. For the number
features I score how *close* the song is to what the user wants, not just whether
the value is high.

#### Algorithm Recipe (finalized)

Every song is scored 0–5 against the user profile using these four rules:

| # | Rule | Points | Why this weight |
| --- | --- | --- | --- |
| 1 | **Genre match** — `song.genre == favorite_genre` | **+2.0** | Strongest identity signal. A pop fan rejecting metal is a hard "no." |
| 2 | **Mood match** — `song.mood == favorite_mood` | **+1.0** | The "vibe." Half of genre — it refines picks *within* a genre but shouldn't override it. |
| 3 | **Energy similarity** — closeness to `target_energy` | **+1.0 × (1 − \|target_energy − song.energy\|)** | Graded, not pass/fail. An exact match earns the full point; far-off earns near 0. Acts as the tie-breaker. |
| 4 | **Acoustic fit** — aligns `likes_acoustic` with `acousticness` | **+1.0 × acousticness** if `likes_acoustic`, else **+1.0 × (1 − acousticness)** | Signed so the signal works for acoustic lovers *and* people who want produced tracks. |

**Maximum possible score: 5.0** (2.0 + 1.0 + 1.0 + 1.0).

The key balance decision: genre counts **twice** as much as mood, and the two
numeric signals top out at 1.0 each — so no single numeric dimension can ever
outweigh a real genre match. A perfectly energy-matched metal song still can't
beat a genuine pop match for a pop fan.

**Worked example** — profile `{genre: pop, mood: happy, energy: 0.8, likes_acoustic: false}`:

- *Sunrise City* (pop, happy, energy 0.82, acoustic 0.18) → 2.0 + 1.0 + 0.98 + 0.82 = **4.80** (top pick)
- *Gym Hero* (pop, intense, energy 0.93, acoustic 0.05) → 2.0 + 0 + 0.87 + 0.95 = **3.82**
- *Iron Verdict* (metal, dark, energy 0.97, acoustic 0.03) → 0 + 0 + 0.83 + 0.97 = **1.80** ← perfect energy still can't compete

### How songs are chosen

First I score each song on its own. Then I rank them by sorting all the songs from
highest score to lowest and taking the top `k`. I split it into these two steps,
score one song, then rank the whole list, because that's basically how the real
apps do it too. The data flow looks like this:

```mermaid
flowchart LR
    A[Input:<br/>User Prefs + songs.csv] --> B[Process:<br/>loop, score each song 0–5]
    B --> C[Output:<br/>sort by score → take top K]
```

### Potential biases I expect

Because I deliberately weighted genre highest, my biggest worry is that the system
**over-prioritizes genre and buries great songs that match the user's mood but sit
in a neighboring genre**. For example a `pop` fan would never see *Rooftop Lights*
(`indie pop`, happy) ranked near the top, even though it matches their mood and
energy perfectly — the `indie pop` label alone costs it 2.0 points. This is the
classic recommender "filter bubble": the more I reward exact genre, the more I trap
the user inside genres they already listed.

A few other biases I expect:

- **Popularity of the catalog's genres.** If most songs in `songs.csv` are one or
  two genres, users whose favorite genre is rare get thin, lower-quality results
  just because there's less to match against.
- **The mood/energy overlap.** Mood and energy partly measure the same thing (an
  "intense" song is usually high-energy), so those two signals can double-count and
  quietly outweigh the acoustic signal.
- **Binary matching is harsh.** Genre and mood are all-or-nothing, so a song that's
  *almost* right (`synthwave` for an `edm` fan) scores the same as one that's
  totally wrong. Partial-credit tiers are noted as future work.

---

## Architecture Overview

Full diagram source: [`diagrams/architecture.mmd`](diagrams/architecture.mmd)

A user request (taste profile + chosen strategy) first passes through an input
guardrail, which clamps or rejects bad values before scoring ever runs. Valid
requests reach the recommender, which scores and ranks songs exactly as
described above. Results then pass through an output guardrail, which flags any
score outside the theoretically possible range for that strategy — a signal of
a scoring bug rather than a normal result. Both guardrail stages write to
`guardrail.log`, so every clamp, rejection, or dropped row is traceable after
the fact.

```
User request → Guardrail (input) → Recommender → Guardrail (output) → Formatted output
                     ↓ warnings/errors                  ↓ warnings/errors
                                    guardrail.log
```

## Design Decisions

The reliability layer (`src/guardrails.py`) wraps `recommend_songs()` rather
than sitting beside it as a separate script — `guarded_recommend_songs()` is
the actual function `main.py` calls, so every recommendation the app produces
passes through validation. A few trade-offs I made:

- **Clamp instead of reject for out-of-range `energy`.** A slightly out-of-range
  value is usually a UI/input mistake, not a signal the whole request is
  untrustworthy, so the guardrail corrects it and logs a warning rather than
  failing the request outright.
- **Drop malformed song rows individually** instead of failing the whole
  catalog load. One bad row in `songs.csv` shouldn't take down the entire
  app — it gets logged and skipped.
- **Fall back to `"balanced"` on an unrecognized strategy name** rather than
  crashing, favoring availability over strict failure, with a warning logged
  so the typo doesn't go unnoticed.
- **Reject (rather than repair) missing required fields or an empty catalog.**
  These aren't recoverable — there's no safe default for a missing
  `genre`/`mood`, so the guardrail raises a clear `GuardrailError` instead of
  guessing.

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows
   ```

2. Install dependencies

   ```bash
   pip install -r requirements.txt
   ```

3. Run the app (every recommendation now passes through the guardrail layer):

   ```bash
   py src/main.py          # Windows
   python src/main.py      # Mac/Linux
   ```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

Run the reliability evaluation (input/output guardrail battery):

```bash
py -m tests.eval_recommender      # Windows
python -m tests.eval_recommender  # Mac/Linux
```

This regenerates [`eval_results.md`](eval_results.md) and writes every
guardrail decision to `guardrail.log`.

---

## Sample Recommendation Output

Loaded songs: 18

============================================================
  🎵 TOP RECOMMENDATIONS
============================================================
  User profile: genre=pop, mood=happy, energy=0.8
------------------------------------------------------------

  1. Sunrise City — Neon Echo
     Score: 4.80 / 5.00
     Reasons:
       • genre match: pop (+2.0)
       • mood match: happy (+1.0)
       • energy 0.82 vs target 0.80 (+0.98)
       • produced sound (acousticness 0.18) (+0.82)

  2. Gym Hero — Max Pulse
     Score: 3.82 / 5.00
     Reasons:
       • genre match: pop (+2.0)
       • energy 0.93 vs target 0.80 (+0.87)
       • produced sound (acousticness 0.05) (+0.95)

  3. Rooftop Lights — Indigo Parade
     Score: 2.61 / 5.00
     Reasons:
       • mood match: happy (+1.0)
       • energy 0.76 vs target 0.80 (+0.96)
       • produced sound (acousticness 0.35) (+0.65)

  4. Mirrorball Nights — Disco Vega
     Score: 1.88 / 5.00
     Reasons:
       • energy 0.80 vs target 0.80 (+1.00)
       • produced sound (acousticness 0.12) (+0.88)

  5. Concrete Kings — Blocktape
     Score: 1.87 / 5.00
     Reasons:
       • energy 0.85 vs target 0.80 (+0.95)
       • produced sound (acousticness 0.08) (+0.92)

============================================================

**Guardrail catching a bad input** (from `guardrail.log`, energy submitted as 4.2):

```
2026-08-02 21:04:37,046 [WARNING] energy=4.2 out of range [0,1], clamped to 1.0
2026-08-02 21:04:37,047 [INFO] Returned 1 recommendations
```

**Guardrail rejecting an unusable request** (missing required field):

```
2026-08-02 21:04:37,047 [ERROR] Request rejected: user_prefs missing required keys: {'mood'}
```

---

## Experiments You Tried

I ran the "Lofi fan" profile (`genre=lofi, mood=chill, energy=0.4,
likes_acoustic=true`) with the diversity re-ranker toggled off, then on, using
the same catalog and strategy. With diversity off, songs are returned in
strict score order. With diversity on, the `_apply_diversity()` penalty (-0.6
for a repeat artist, -0.3 for a repeat genre) visibly changed which songs
surfaced after the top pick — a second song from the same artist as an
already-selected track dropped in the ranking once both penalties applied to
it. This confirmed the diversity logic isn't just re-sorting by raw score;
it's actively spreading recommendations across different artists and genres
once one reappears.

I also ran the three core profiles (High-Energy Pop, Chill Lofi, Deep Intense
Rock) under the balanced strategy and confirmed each one's top pick matched
its intended taste. The pop profile's top pick was a strong genre+mood match,
while a metal song in that same run scored lowest despite having the closest
energy match to the target — consistent with the weighting decision
documented above, where genre outweighs even a near-perfect energy match.

---

## Testing Summary

**7/7 reliability tests passed**, covering: a normal request, deterministic/
repeatable output across repeated runs, an out-of-range energy value
(clamped), a missing required field (rejected), an empty song catalog
(rejected), malformed song rows in the catalog (dropped individually, valid
ones still returned), and an unrecognized strategy name (falls back to the
default). Full results table: [eval_results.md](eval_results.md).

---

## Limitations and Risks

- **Small catalog.** 18 songs total, so results for any one profile are
  shaped as much by what happens to exist in `songs.csv` as by the scoring
  logic itself.
- **No lyrics or language understanding.** Mood and genre are hand-labeled
  tags, not derived from the audio or lyrics.
- **Fixed diversity penalties.** The -0.6/-0.3 repeat-artist/repeat-genre
  penalties in `_apply_diversity()` are constants I chose, not tuned against
  any real listening data, so they may be too aggressive or too weak
  depending on the catalog's makeup.
- **The reliability layer doesn't catch logical scoring bugs**, only
  out-of-range or malformed data. A change to the scoring weights that
  produced a technically valid but wrong ranking would still pass every
  current guardrail check.
- **Guardrail decisions aren't surfaced to the end user.** They're only
  visible in `guardrail.log`, so a user wouldn't know their energy value got
  silently clamped unless they check the log themselves.

I also couldn't build a hybrid recommender. A hybrid needs collaborative
filtering, which relies on data about many users' listening history (who played
or liked what). My dataset only has song attributes, and there's just one made-up
user, so there's no "crowd" behavior to learn from. Content-based filtering is the
only method my data can actually support. Adding collaborative filtering would
mean first generating fake user listening data, which I've noted as future work.

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Building this made me realize a recommender is really just data plus a formula for
turning that data into a single number, and then sorting by it. Each song gets
scored on a few features,  genre, mood, energy, and sound, and the "prediction" is
just which songs land at the top after ranking. There's no magic and, in my
version, no machine learning at all: I *chose* the weights (genre worth 2 points,
mood worth 1, and so on), and those choices completely decide what gets recommended.
That was the big lesson,  the model doesn't discover what's good, it just faithfully
follows the priorities I encoded. When I ran different profiles, the results felt
personalized even though it was a handful of addition rules, which showed me how
even simple systems can *feel* intelligent.

The unfairness part surprised me the most. Because I weighted genre highest and
matched it by exact text, the system builds a "filter bubble": a pop fan keeps
getting pop and never sees a great `indie pop` song one label away. My experiments
also showed quieter biases,  capitalized input like `"Pop"` silently loses points,
a missing energy value defaults to a preference the user never set, and tie-breaks
always favor songs earlier in the file. None of these are intentional, and that's
exactly the point: bias in real recommenders usually isn't someone being unfair on
purpose, it's the consequences of small design and data choices adding up. It made
me see every "For You" feed as a set of someone's weighting decisions, which decide
not just what I see, but what I never get the chance to see.

Adding the reliability layer on top changed how I think about that formula: it's
not enough for the math to be right in the happy-path case, the system also has to
know what to do when the input isn't what you expected. That's a different skill
than designing the scoring rule itself; it's closer to defensive programming, where
you're constantly asking what's the worst thing a caller could hand me here, and
what should happen instead of a crash.