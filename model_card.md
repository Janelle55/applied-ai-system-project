# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name  

**VibeMatch 1.0**

A tiny, fully explainable music recommender. The name is a reminder of the goal:
match a listener's "vibe" (genre, mood, energy, and sound) to songs, and always be
able to say *why*.

---

## 2. Intended Use  

**Goal / task.** VibeMatch takes a short taste profile — a favorite genre, a
favorite mood, a target energy level, and whether the person likes acoustic music —
and suggests the songs from a small catalog that best fit it. For every suggestion
it also prints the exact reasons and points, so a person can see how the score was
built.

**Who it's for.** This is a **classroom / learning tool**, not a real product. It
is meant to help me understand how content-based recommenders turn data into ranked
suggestions and where bias can creep in.

**Assumptions it makes about the user.**
- The user can describe their taste as one genre, one mood, and one energy number.
- The user types those values the same way they appear in the data (lowercase,
  exact spelling).
- The user wants songs *similar* to their profile, not surprising or new ones.

**What it is NOT designed for.**
- Real listeners or production apps — the catalog is only 18 songs.
- People with mixed or cross-genre taste (it only accepts one favorite genre).
- Any decision that matters (it has no idea about lyrics, language, artist, or
  culture, and shouldn't be used to judge music quality or filter what people hear).

---

## 3. How the Model Works  

Think of each song as being graded in four buckets, and the buckets are added up
into a single score from 0 to 5.

- **Genre (worth the most, 2 points):** if the song's genre is exactly the user's
  favorite genre, it earns 2 points. Nothing otherwise.
- **Mood (1 point):** if the song's mood exactly matches the user's favorite mood,
  it earns 1 point.
- **Energy (up to 1 point):** instead of yes/no, this rewards *closeness*. A song
  whose energy is right on the user's target gets the full point, and the further
  away it is, the fewer points it gets.
- **Sound / acoustic (up to 1 point):** if the user likes acoustic music, songs
  that sound more acoustic get more points; if they prefer produced/electronic
  songs, it flips so the more-produced songs score higher.

Every song is scored on its own, then the whole list is sorted from highest to
lowest and the top few are shown. Ties are broken by song ID.

**The key design choice:** genre is worth *twice* as much as anything else, and the
two number buckets each max out at 1 point. That was on purpose so a real genre
match can't be beaten by a song that just happens to have the right energy. The
trade-off (which the testing confirmed) is that this makes the system very "loyal"
to the exact genre word the user typed.

**What I changed from the starter:** the starter only had function stubs. I wrote
the full scoring rule above, made one shared scoring function so the dict-based and
object-based paths can't drift apart, added human-readable reason strings for every
song, and made the CSV load from a path relative to the script so it runs from any
folder.

---

## 4. Data  

- **Size:** 18 songs, stored in `data/songs.csv`. This is the starter catalog; I
  did not add or remove songs.
- **Features per song:** `id`, `title`, `artist`, `genre`, `mood`, `energy`,
  `tempo_bpm`, `valence`, `danceability`, `acousticness`. Only four (`genre`,
  `mood`, `energy`, `acousticness`) are actually used in scoring right now.
- **Genres represented:** pop, lofi, rock, ambient, jazz, synthwave, indie pop, hip
  hop, classical, r&b, edm, metal, country, reggae, disco — mostly **one song per
  genre**, with pop and lofi being the only ones that repeat.
- **Moods represented:** happy, chill, intense, focused, moody, energetic,
  melancholy, romantic, uplifting, dark, nostalgic, hopeful, playful, relaxed.
- **What's missing:** the catalog is tiny and every genre is nearly unique, so
  there's very little variety to choose from within a genre. Common moods people
  actually search for — like **"sad"** — aren't in the data at all, which the
  testing showed causes silent misses. There's also no information about listeners
  (no play history), so collaborative filtering isn't possible with this data.

---

## 5. Strengths  

- **It's fully explainable.** Every recommendation prints the exact rules and
  points behind it. There is no black box — I can always answer "why this song?"
- **It works well for clear, single-genre listeners.** The three normal test
  profiles all returned sensible top picks: *Chill Lofi* → *Library Rain* (4.86),
  *Deep Intense Rock* → *Storm Runner* (4.89), *High-Energy Pop* → *Sunrise City*
  (4.74). These matched my own intuition.
- **The energy rule is graceful.** Because energy rewards *closeness* instead of a
  hard yes/no, it acts as a smooth tie-breaker and ranks near-misses sensibly.
- **The code paths agree.** Both the dictionary version and the object version call
  the same core scoring function, so they can't quietly disagree, and the starter
  tests pass.

---

## 6. Limitations and Bias 

The clearest weakness I found during Phase 4 is a **genre "filter bubble."** Genre
is worth +2.0 — twice any other signal — and it only fires on an *exact* text
match. That combination means the system traps a listener inside the exact genre
label they typed and can't reward a great song sitting one label away. In the
**High-Energy Pop** run, *Rooftop Lights* (`indie pop`, `happy`, energy 0.76) is
arguably a perfect match for a happy-pop fan, yet it ranked only #3 because
`"indie pop" != "pop"` costs it the entire 2.0-point genre bonus. Meanwhile
*Gym Hero* (`pop`, but `intense`) beat it just for carrying the exact `pop` label.
So the scoring quietly favors users whose taste maps onto a single tidy genre word
and penalizes anyone with cross-genre or "adjacent-genre" taste.

A few more limitations the experiments exposed:

- **Exact-match is brittle and silent.** The **Case mismatch** profile (`"Pop"`,
  `"Happy"`) lost *both* the genre and mood bonuses over capital letters — the true
  pop/happy song fell to #5 — with no warning to the user. Typos, spacing, or
  unknown values (like the mood `"sad"`, which isn't in the catalog) all fail the
  same silent way.
- **No input validation on `energy`.** The **Out-of-range energy (2.0)** profile
  produced *negative* energy points (e.g. `+-0.65`), so scores stop meaning
  "x out of 5." The formula `1 − |target − energy|` is never clamped to 0–1.
- **Underused catalog features.** `tempo_bpm`, `valence`, and `danceability` are
  loaded but never scored, so two songs that feel very different can look identical
  to the model.
- **Small, uneven catalog.** With only 18 songs and most genres appearing once or
  twice, a user whose favorite genre is rare gets thin results, and low `id` songs
  win every score tie (ties break by ascending `id`), a small structural bias.

---

## 7. Evaluation  

### How I tested it

I stress-tested the recommender by defining several user profiles in
`src/main.py` and printing the **top 5** for each (run with `py src/main.py`).
Three were "normal" listeners and four were adversarial edge cases meant to try
to trick the scorer:

| Profile | Preferences | Purpose |
| --- | --- | --- |
| **High-Energy Pop** | pop / happy / 0.9 / not acoustic | typical upbeat listener |
| **Chill Lofi** | lofi / chill / 0.35 / acoustic | typical calm listener |
| **Deep Intense Rock** | rock / intense / 0.9 / not acoustic | typical high-energy rock listener |
| **Conflict** | pop / **sad** / 0.9 | a mood that contradicts high energy (and isn't in the catalog) |
| **Case mismatch** | **Pop** / **Happy** / 0.8 | capitalized labels |
| **Out-of-range energy** | lofi / chill / **2.0** | invalid numeric input |
| **Empty profile** | *(nothing)* | no preferences at all |

For each I checked: did the intended genre/mood songs rise to the top, did the
scores stay on the 0–5 scale, and did the *reasons* printed under each song
actually justify the ranking.

### Does it match my intuition?

For the three normal profiles, **yes**. *Chill Lofi* returned *Library Rain* and
*Midnight Coding* at the top (both lofi/chill, gentle and acoustic) — exactly what
I'd want on a study playlist. *Deep Intense Rock* correctly crowned *Storm Runner*
(rock/intense) at 4.89. These feel right.

### What surprised me

The edge cases were the surprise. The **Case mismatch** profile was the biggest
one: just capitalizing `"Pop"` and `"Happy"` knocked the genuinely perfect
*Sunrise City* all the way down to #5 and handed the top spots to disco and hip-hop
songs — because the exact-text match silently failed. The **Conflict** profile
also surprised me: I asked for a `sad` mood but got the most *intense* pop song
(*Gym Hero*) first, because `"sad"` isn't in the catalog so the mood rule simply
contributes nothing and high energy takes over.

### Why does "Gym Hero" keep showing up? (plain-language explanation)

Imagine each song earns points in four buckets: **genre** (worth the most, 2
points), **mood** (1 point), **energy closeness** (up to 1 point), and **sound
type** (up to 1 point). *Gym Hero* is a **pop** song, so for any pop fan it
instantly banks the big 2-point genre bonus. It's also very high energy and very
"produced" (not acoustic), so it grabs almost the full point in those two buckets
too. The only bucket it misses is mood — it's labelled *intense*, not *happy*. But
missing that single 1-point bucket isn't enough to drop it: 2 + energy + sound
still adds up to about 3.9 out of 5. So even someone who just wants "happy pop"
keeps seeing *Gym Hero* near the top, because our system rewards *being pop and
energetic* far more than it rewards *being happy*. That's a sign the genre weight
is doing a lot of the work.

### Comparing pairs of profiles

- **High-Energy Pop vs. Chill Lofi:** These are near-opposites and the output
  shows it. The pop profile fills the top with high-energy, non-acoustic tracks
  (*Sunrise City*, *Gym Hero*), while the lofi profile shifts entirely toward
  low-energy, highly acoustic tracks (*Library Rain*, *Midnight Coding*). This
  makes sense: the two profiles ask for opposite `energy` targets and opposite
  `likes_acoustic` values, so every numeric bucket pushes in the reverse direction.
- **High-Energy Pop vs. Deep Intense Rock:** Both want high energy (0.9) and no
  acoustics, so their *lower* ranks look almost identical (*Neon Horizon*,
  *Iron Verdict* appear in both). The difference is entirely at the top, driven by
  genre: pop surfaces *Sunrise City*, rock surfaces *Storm Runner*. This confirms
  genre is the deciding signal while energy/acoustics act as the tie-breakers.
- **High-Energy Pop vs. Conflict (sad):** Same genre and energy, only the mood
  differs (`happy` → `sad`). The result: *Sunrise City* and *Gym Hero* simply swap
  positions. Because `sad` matches nothing, the mood bonus vanishes for everyone
  and the ranking collapses onto genre + energy — proving the mood rule only
  matters when the mood actually exists in the catalog.

### Experiment: doubling energy, halving genre

Following Step 3, I temporarily set `ENERGY_WEIGHT = 2.0` and `GENRE_WEIGHT = 1.0`
in `recommender.py` (the maximum score stays 5.0 = 1 + 1 + 2 + 1, so the math is
still valid), then reverted afterward. For **High-Energy Pop**, the top two
(*Sunrise City*, *Gym Hero*) stayed put, but pure **energy matches from the wrong
genre climbed into the top 5** — *Storm Runner* (rock) and *Neon Horizon* (edm)
pushed in at #4/#5, displacing the exact-genre-only songs. So the change made the
list *different, not obviously more accurate*: it loosened the genre filter bubble
(good for variety) but started recommending rock/edm to a pop fan (bad for
precision). It confirmed that the genre weight is what keeps recommendations
"on-genre."

### Terminal output for each profile

Core profiles:

```
>>> Profile: High-Energy Pop
============================================================
  🎵 TOP RECOMMENDATIONS
============================================================
  User profile: genre=pop, mood=happy, energy=0.9, likes_acoustic=False
------------------------------------------------------------

  1. Sunrise City — Neon Echo
     Score: 4.74 / 5.00
     Reasons:
       • genre match: pop (+2.0)
       • mood match: happy (+1.0)
       • energy 0.82 vs target 0.90 (+0.92)
       • produced sound (acousticness 0.18) (+0.82)

  2. Gym Hero — Max Pulse
     Score: 3.92 / 5.00
     Reasons:
       • genre match: pop (+2.0)
       • energy 0.93 vs target 0.90 (+0.97)
       • produced sound (acousticness 0.05) (+0.95)

  3. Rooftop Lights — Indigo Parade
     Score: 2.51 / 5.00
     Reasons:
       • mood match: happy (+1.0)
       • energy 0.76 vs target 0.90 (+0.86)
       • produced sound (acousticness 0.35) (+0.65)

  4. Neon Horizon — Pulsewave
     Score: 1.91 / 5.00
     Reasons:
       • energy 0.95 vs target 0.90 (+0.95)
       • produced sound (acousticness 0.04) (+0.96)

  5. Iron Verdict — Ashfall
     Score: 1.90 / 5.00
     Reasons:
       • energy 0.97 vs target 0.90 (+0.93)
       • produced sound (acousticness 0.03) (+0.97)
============================================================

>>> Profile: Chill Lofi
============================================================
  🎵 TOP RECOMMENDATIONS
============================================================
  User profile: genre=lofi, mood=chill, energy=0.35, likes_acoustic=True
------------------------------------------------------------

  1. Library Rain — Paper Lanterns
     Score: 4.86 / 5.00
     Reasons:
       • genre match: lofi (+2.0)
       • mood match: chill (+1.0)
       • energy 0.35 vs target 0.35 (+1.00)
       • acoustic sound (acousticness 0.86) (+0.86)

  2. Midnight Coding — LoRoom
     Score: 4.64 / 5.00
     Reasons:
       • genre match: lofi (+2.0)
       • mood match: chill (+1.0)
       • energy 0.42 vs target 0.35 (+0.93)
       • acoustic sound (acousticness 0.71) (+0.71)

  3. Focus Flow — LoRoom
     Score: 3.73 / 5.00
     Reasons:
       • genre match: lofi (+2.0)
       • energy 0.40 vs target 0.35 (+0.95)
       • acoustic sound (acousticness 0.78) (+0.78)

  4. Spacewalk Thoughts — Orbit Bloom
     Score: 2.85 / 5.00
     Reasons:
       • mood match: chill (+1.0)
       • energy 0.28 vs target 0.35 (+0.93)
       • acoustic sound (acousticness 0.92) (+0.92)

  5. Coffee Shop Stories — Slow Stereo
     Score: 1.87 / 5.00
     Reasons:
       • energy 0.37 vs target 0.35 (+0.98)
       • acoustic sound (acousticness 0.89) (+0.89)
============================================================

>>> Profile: Deep Intense Rock
============================================================
  🎵 TOP RECOMMENDATIONS
============================================================
  User profile: genre=rock, mood=intense, energy=0.9, likes_acoustic=False
------------------------------------------------------------

  1. Storm Runner — Voltline
     Score: 4.89 / 5.00
     Reasons:
       • genre match: rock (+2.0)
       • mood match: intense (+1.0)
       • energy 0.91 vs target 0.90 (+0.99)
       • produced sound (acousticness 0.10) (+0.90)

  2. Gym Hero — Max Pulse
     Score: 2.92 / 5.00
     Reasons:
       • mood match: intense (+1.0)
       • energy 0.93 vs target 0.90 (+0.97)
       • produced sound (acousticness 0.05) (+0.95)

  3. Neon Horizon — Pulsewave
     Score: 1.91 / 5.00
     Reasons:
       • energy 0.95 vs target 0.90 (+0.95)
       • produced sound (acousticness 0.04) (+0.96)

  4. Iron Verdict — Ashfall
     Score: 1.90 / 5.00
     Reasons:
       • energy 0.97 vs target 0.90 (+0.93)
       • produced sound (acousticness 0.03) (+0.97)

  5. Concrete Kings — Blocktape
     Score: 1.87 / 5.00
     Reasons:
       • energy 0.85 vs target 0.90 (+0.95)
       • produced sound (acousticness 0.08) (+0.92)
============================================================
```

Adversarial / edge-case profiles:

```
>>> Profile: Conflict: high energy but 'sad' mood
============================================================
  User profile: genre=pop, mood=sad, energy=0.9
------------------------------------------------------------
  1. Gym Hero — Max Pulse            Score: 3.92 / 5.00
       • genre match: pop (+2.0)
       • energy 0.93 vs target 0.90 (+0.97)
       • produced sound (acousticness 0.05) (+0.95)
  2. Sunrise City — Neon Echo        Score: 3.74 / 5.00
       • genre match: pop (+2.0)
       • energy 0.82 vs target 0.90 (+0.92)
       • produced sound (acousticness 0.18) (+0.82)
  3. Neon Horizon — Pulsewave        Score: 1.91 / 5.00
  4. Iron Verdict — Ashfall          Score: 1.90 / 5.00
  5. Storm Runner — Voltline         Score: 1.89 / 5.00
   → 'sad' isn't in the catalog, so the mood bonus never fires and high-energy
     pop wins anyway. The conflict is silently ignored.
============================================================

>>> Profile: Case mismatch ('Pop' / 'Happy')
============================================================
  User profile: genre=Pop, mood=Happy, energy=0.8
------------------------------------------------------------
  1. Mirrorball Nights — Disco Vega  Score: 1.88 / 5.00
  2. Concrete Kings — Blocktape      Score: 1.87 / 5.00
  3. Gym Hero — Max Pulse            Score: 1.82 / 5.00
  4. Neon Horizon — Pulsewave        Score: 1.81 / 5.00
  5. Sunrise City — Neon Echo        Score: 1.80 / 5.00
   → Capital letters break the exact-match: BOTH genre and mood bonuses are lost,
     so the real pop/happy song (Sunrise City) sinks to #5.
============================================================

>>> Profile: Out-of-range energy (2.0)
============================================================
  User profile: genre=lofi, mood=chill, energy=2.0, likes_acoustic=True
------------------------------------------------------------
  1. Library Rain — Paper Lanterns   Score: 3.21 / 5.00
       • energy 0.35 vs target 2.00 (+-0.65)   ← NEGATIVE, not clamped
  2. Midnight Coding — LoRoom        Score: 3.13 / 5.00
       • energy 0.42 vs target 2.00 (+-0.58)
  3. Focus Flow — LoRoom             Score: 2.18 / 5.00
  4. Spacewalk Thoughts — Orbit Bloom Score: 1.20 / 5.00
  5. Coffee Shop Stories — Slow Stereo Score: 0.26 / 5.00
   → energy > 1.0 makes the energy term go negative; scores stop meaning "x/5."
============================================================

>>> Profile: Empty profile
============================================================
  User profile: (no preferences given)
------------------------------------------------------------
  1. Velvet Hours — Saint Mireille   Score: 1.14 / 5.00
  2. Mirrorball Nights — Disco Vega  Score: 1.08 / 5.00
  3. Concrete Kings — Blocktape      Score: 1.07 / 5.00
  4. Night Drive Loop — Neon Echo    Score: 1.03 / 5.00
  5. Gym Hero — Max Pulse            Score: 1.02 / 5.00
   → With no preferences it still returns confident results, driven only by the
     default energy target (0.0) and "produced sound" — no guard for empty input.
============================================================
```

---

## 8. Future Work — Ideas for Improvement

If I kept developing VibeMatch, my top three changes would be:

1. **Make matching forgiving.** Lowercase and trim the user's input before
   comparing, and give *partial credit* for related genres (so `"indie pop"` earns
   most of the `"pop"` bonus). This directly fixes the case-sensitivity bug and the
   genre filter bubble I found in testing.
2. **Validate the numbers.** Clamp `energy` to the 0–1 range so bad input can't
   push scores negative or off the "out of 5" scale, and warn (instead of silently
   scoring) when a genre or mood isn't in the catalog.
3. **Use more of the data and add variety.** Bring `tempo_bpm`, `valence`, and
   `danceability` into the score, grow the catalog well past 18 songs, and add a
   small "diversity" step so the top 5 aren't all near-duplicates.

---

## 9. Personal Reflection  

**Biggest learning moment.** The moment it clicked was seeing that a "recommendation"
is really just *sorting by a number I chose the formula for*. Once I set the weights,
the "smart" behavior fell out automatically — and so did the bias. Watching *Gym
Hero* keep showing up for "happy pop" fans made it real: I hadn't told it to prefer
energetic songs, but my weighting did anyway.

**How AI tools helped, and when I double-checked.** The AI assistant was great for
suggesting adversarial profiles I wouldn't have thought of (like capitalized input
and out-of-range energy) and for speeding up the experiment. But I had to
double-check its claims against the *actual* terminal output — for example, I only
trusted the "case mismatch breaks everything" finding after I ran it myself and saw
the real pop/happy song drop to #5. The AI was a good idea-generator, but the
program's real output was the source of truth.

**What surprised me.** How *simple* the whole thing is, yet how much it still "feels"
like a recommendation. There's no machine learning here — just four addition rules —
and the results still look thoughtful, complete with reasons. That's a little
unsettling: a system can feel intelligent and personalized while being a handful of
`if` statements with weights.

**What I'd try next.** I'd fix the exact-match brittleness first (lowercasing and
partial genre credit), then grow the catalog and pull in the unused features
(tempo, valence, danceability) to see whether richer data makes the picks feel more
personal — or just introduces new biases to hunt down.

**How this changed how I think about music apps.** I now assume every "For You"
playlist is someone's weighting choices, not neutral magic. The choices about what
to reward decide what I see — and just as importantly, what I never see.

---

## 10. Applied AI System Extension: Reliability Layer Reflection

This section covers the extension I built on top of VibeMatch for the applied AI
system project: a reliability and guardrail layer (`src/guardrails.py`) that
validates every request before scoring and every result before it's shown, and
logs every decision to `guardrail.log`.

**How AI tools helped, and one flawed suggestion I caught.** I worked with an AI
assistant to design and build the guardrail layer and the eval script. One
genuinely helpful suggestion was making `guarded_recommend_songs()` the actual
function `main.py` calls, instead of writing the guardrail as a separate script
that ran alongside the real app. That was the difference between the reliability
layer being a real part of the system and just being a checkbox. Every
recommendation the app produces now actually passes through validation, not just
the ones I remembered to test.

But the first version the assistant gave me had a bug: it imported from
`src.recommender` instead of just `recommender`, assuming a package structure my
project doesn't actually use. My `main.py` imports flatly, since I run it directly
with `py src/main.py`, so Python puts `src/` on the path automatically. When I ran
it, I got `ModuleNotFoundError: No module named 'src'`, a real crash from a wrong
assumption about how my own project was laid out. I had to catch it from the
actual terminal error, not just trust that the code would work, and only after
pasting the traceback back did we find and fix the mismatched import style. It was
a good reminder that AI-suggested code has to be run and verified against your
actual project, not accepted just because it looks reasonable.

**Testing results.** The eval script (`tests/eval_recommender.py`) runs 7 cases:
a normal request, a repeated request (checking the ranking is deterministic), an
out-of-range energy value, a missing required field, an empty catalog, malformed
song rows, and an unrecognized strategy name. All 7 passed. The full results are
in `eval_results.md`, and every guardrail decision along the way is recorded in
`guardrail.log`.

**Limitations of the reliability layer.** The guardrail catches malformed or
out-of-range *data*, but it can't catch a scoring rule that's logically wrong
while still producing a technically valid, in-range number. That kind of bug
would pass every check I built and still need a human reading the score reasons
to catch. The diversity re-ranker's penalty values (-0.6 for a repeat artist, -0.3
for a repeat genre) are also constants I chose, not values tuned against any real
listening behavior. And right now, guardrail decisions like a clamped energy value
are only visible in the log file, so a user running the CLI wouldn't know their
input got silently corrected unless they went and checked `guardrail.log`
themselves.

---

## 11. Could This System Be Misused?

Two ways I can see this being misused, both tied to how the reliability layer
itself works, not just the recommender:

**"Testing theater."** The eval script only proves the system handles the 7 cases
I chose to write. It would be easy, for me or anyone extending this system, to
write an eval suite that only covers inputs already known to pass, then point to
"7/7 tests passed" as proof of reliability without the tests actually exercising
the system's real weak points. A reliability layer is only as honest as the cases
it's tested against; a passing eval script can create false confidence if nobody
checks whether the test cases were chosen fairly.

**Gaming the scoring through tags, not audio.** Because genre and mood are
plain-text labels compared with an exact match, and genre is worth the most
points (+2.0), anyone entering data into `songs.csv` could inflate a song's
ranking just by relabeling its genre or mood field to whatever's most rewarded
by common user profiles, without changing anything about the actual song. In a
real product with user-submitted metadata, this is the same mechanism behind SEO
keyword-stuffing: the score reflects what the data claims about itself, not
necessarily what's true.

**How I'd prevent it.** For the first risk, the fix isn't more guardrail code.
It's process: eval test cases should be reviewed by someone other than whoever
wrote the feature, specifically looking for cases likely to fail, not just cases
likely to pass. For the second, the system would need some form of verified or
audited metadata (e.g., genre tags confirmed against a trusted source) rather
than trusting whatever's in the CSV, plus rate-limiting or flagging catalogs where
one song's metadata changes suspiciously often.

---

## 12. What Surprised Me While Testing Reliability

Looking at `eval_results.md`, every row says "Pass," including the two that read
"Pass (correctly rejected)." At first that framing bothered me: a test that ends
in the system refusing to do anything still counts as a pass. But that's actually
the point of a reliability test. Success isn't "the system produced an answer,"
it's "the system did the right thing given the input," and sometimes the right
thing is to refuse.

The more concrete surprise came from the malformed catalog test. `guardrail.log`
shows the request started with 6 songs, dropped 2 of them (one missing a genre,
one with an invalid energy value), and still returned recommendations built from
the 4 that were left. On paper that's "Pass, malformed rows dropped." But if I
only glanced at the top line of `eval_results.md`, I would never know that a third
of the catalog silently disappeared before scoring even ran. A passing test can
hide exactly how much of the input got thrown out along the way, which made me
realize a single pass/fail label isn't enough. The detail column matters as much
as the result column, maybe more.