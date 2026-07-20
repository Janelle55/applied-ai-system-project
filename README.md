# 🎵 Music Recommender Simulation

## Project Summary

In this project you will build and explain a small music recommender system.

Your goal is to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what your system gets right and wrong
- Reflect on how this mirrors real world AI recommenders

Replace this paragraph with your own summary of what your version does.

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

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Recommendation Output

Paste a sample of your recommender's output here as a text block so a reader can see what it produces:

```
# e.g.:
# User profile: genre=indie, mood=chill, energy=low
# Recommendations:
#   1. ...
#   2. ...
#   3. ...
```

**Screenshot or video** *(optional)*: <!-- Insert a screenshot or demo video link here -->

---

## Experiments You Tried

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users

---

## Limitations and Risks

Summarize some limitations of your recommender.

Examples:

- It only works on a tiny catalog
- It does not understand lyrics or language
- It might over favor one genre or mood

I also couldn't build a hybrid recommender. A hybrid needs collaborative
filtering, which relies on data about many users' listening history (who played
or liked what). My dataset only has song attributes, and there's just one made-up
user, so there's no "crowd" behavior to learn from. Content-based filtering is the
only method my data can actually support. Adding collaborative filtering would
mean first generating fake user listening data, which I've noted as future work.

You will go deeper on this in your model card.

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

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Building this made me realize a recommender is really just data plus a formula for
turning that data into a single number, and then sorting by it. Each song gets
scored on a few features — genre, mood, energy, and sound — and the "prediction" is
just which songs land at the top after ranking. There's no magic and, in my
version, no machine learning at all: I *chose* the weights (genre worth 2 points,
mood worth 1, and so on), and those choices completely decide what gets recommended.
That was the big lesson — the model doesn't discover what's good, it just faithfully
follows the priorities I encoded. When I ran different profiles, the results felt
personalized even though it was a handful of addition rules, which showed me how
even simple systems can *feel* intelligent.

The unfairness part surprised me the most. Because I weighted genre highest and
matched it by exact text, the system builds a "filter bubble": a pop fan keeps
getting pop and never sees a great `indie pop` song one label away. My experiments
also showed quieter biases — capitalized input like `"Pop"` silently loses points,
a missing energy value defaults to a preference the user never set, and tie-breaks
always favor songs earlier in the file. None of these are intentional, and that's
exactly the point: bias in real recommenders usually isn't someone being unfair on
purpose, it's the consequences of small design and data choices adding up. It made
me see every "For You" feed as a set of someone's weighting decisions, which decide
not just what I see, but what I never get the chance to see.



