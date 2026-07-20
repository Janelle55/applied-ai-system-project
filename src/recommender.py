import csv
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field

@dataclass
class Song:
    """
    Represents a song and its attributes.
    Required by tests/test_recommender.py

    The last five fields are the Challenge-1 "advanced" attributes. They have
    defaults so older code (and the starter tests) can build a Song without them.
    """
    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float
    # --- Challenge 1: advanced features ---
    popularity: int = 50                                  # 0–100
    release_decade: int = 2020                            # e.g. 1980, 1990, 2020
    mood_tags: List[str] = field(default_factory=list)    # e.g. ["euphoric", "upbeat"]
    language: str = "en"                                  # e.g. "en", "instrumental"
    explicit: bool = False

@dataclass
class UserProfile:
    """
    Represents a user's taste preferences.
    Required by tests/test_recommender.py

    The last four fields are optional Challenge-1 preferences; when left at their
    defaults the extra scoring rules simply don't fire, so behavior matches the
    original four-signal model.
    """
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: bool
    # --- Challenge 1: advanced preferences (all opt-in) ---
    target_decade: Optional[int] = None
    desired_mood_tags: List[str] = field(default_factory=list)
    popularity_pref: Optional[str] = None                 # "popular" | "obscure" | None
    avoid_explicit: bool = False

# ---------------------------------------------------------------------------
# Challenge 2: Strategy pattern for scoring modes
# ---------------------------------------------------------------------------
# Point weights for the finalized Algorithm Recipe (see README "How a score is
# computed"). Genre counts twice as much as mood; the two numeric signals top out
# at 1.0 each, so no numeric dimension can outweigh a real genre match. These
# constants are the "balanced" mode's weights.
GENRE_WEIGHT = 2.0
MOOD_WEIGHT = 1.0
ENERGY_WEIGHT = 1.0
ACOUSTIC_WEIGHT = 1.0


@dataclass
class ScoringWeights:
    """
    A bundle of weights that fully defines one scoring "mode".

    Instead of hard-coding constants inside the scoring function, each mode is a
    ScoringWeights object. Swapping the object swaps the strategy — this is a
    lightweight Strategy pattern where the "strategy" is data, not a subclass, so
    adding a new mode is a one-line dictionary entry.
    """
    genre: float = GENRE_WEIGHT
    mood: float = MOOD_WEIGHT
    energy: float = ENERGY_WEIGHT
    acoustic: float = ACOUSTIC_WEIGHT
    # advanced-feature weights (only matter when the user supplies the pref)
    mood_tags: float = 1.0
    decade: float = 0.5
    popularity: float = 0.5
    explicit_penalty: float = 1.0


# The available scoring modes. "balanced" reproduces the original recipe exactly.
STRATEGIES: Dict[str, ScoringWeights] = {
    "balanced": ScoringWeights(),
    "genre-first": ScoringWeights(
        genre=3.0, mood=0.5, energy=0.5, acoustic=0.5,
        mood_tags=0.5, decade=0.25, popularity=0.25,
    ),
    "mood-first": ScoringWeights(
        genre=1.0, mood=2.0, energy=0.75, acoustic=0.5,
        mood_tags=2.0, decade=0.25, popularity=0.25,
    ),
    "energy-focused": ScoringWeights(
        genre=0.75, mood=0.5, energy=3.0, acoustic=0.5,
        mood_tags=0.5, decade=0.25, popularity=0.5,
    ),
}
DEFAULT_STRATEGY = "balanced"


def get_weights(strategy: str) -> ScoringWeights:
    """Return the ScoringWeights for a named strategy, falling back to balanced."""
    return STRATEGIES.get(strategy, STRATEGIES[DEFAULT_STRATEGY])


def load_songs(csv_path: str) -> List[Dict]:
    """
    Loads songs from a CSV file into a list of dictionaries.

    Every row in the CSV is text, so the columns are converted to their proper
    Python types:
      - ``id``, ``tempo_bpm``, ``popularity`` and ``release_decade`` become ``int``
      - ``energy``, ``valence``, ``danceability`` and ``acousticness`` become ``float``
      - ``explicit`` becomes ``bool``
      - ``mood_tags`` (pipe-separated in the CSV) becomes a ``list[str]``
    The remaining columns (``title``, ``artist``, ``genre``, ``mood``, ``language``)
    stay as strings. Columns that are absent are simply skipped, so old CSVs still
    load.

    Required by src/main.py
    """
    int_fields = {"id", "tempo_bpm", "popularity", "release_decade"}
    float_fields = {"energy", "valence", "danceability", "acousticness"}
    bool_fields = {"explicit"}
    list_fields = {"mood_tags"}

    songs: List[Dict] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            song: Dict = {}
            for key, value in row.items():
                if key in int_fields:
                    song[key] = int(value)
                elif key in float_fields:
                    song[key] = float(value)
                elif key in bool_fields:
                    song[key] = value.strip().lower() in {"true", "1", "yes"}
                elif key in list_fields:
                    song[key] = [tag.strip() for tag in value.split("|") if tag.strip()]
                else:
                    song[key] = value
            songs.append(song)

    print(f"Loaded songs: {len(songs)}")
    return songs


def _score_features(
    *,
    fav_genre: Optional[str],
    fav_mood: Optional[str],
    target_energy: float,
    likes_acoustic: bool,
    genre: str,
    mood: str,
    energy: float,
    acousticness: float,
    weights: ScoringWeights,
    # advanced preferences (opt-in) + advanced song attributes
    target_decade: Optional[int] = None,
    desired_mood_tags: Optional[List[str]] = None,
    popularity_pref: Optional[str] = None,
    avoid_explicit: bool = False,
    release_decade: Optional[int] = None,
    mood_tags: Optional[List[str]] = None,
    popularity: Optional[int] = None,
    explicit: bool = False,
) -> Tuple[float, List[str]]:
    """
    Core scoring logic shared by score_song() (dicts) and Recommender (objects).
    Returns (score, reasons) where reasons explains which rules fired.

    The first four rules are the original recipe (weighted by ``weights``). The
    advanced rules only contribute when the user actually supplies the matching
    preference, so a profile that ignores them scores exactly as it did before.
    """
    score = 0.0
    reasons: List[str] = []

    # Rule 1: exact genre match — the strongest single signal.
    if genre == fav_genre:
        score += weights.genre
        reasons.append(f"genre match: {genre} (+{weights.genre:.1f})")

    # Rule 2: exact mood match.
    if mood == fav_mood:
        score += weights.mood
        reasons.append(f"mood match: {mood} (+{weights.mood:.1f})")

    # Rule 3: energy similarity — graded by closeness to the target.
    energy_points = weights.energy * (1 - abs(target_energy - energy))
    score += energy_points
    reasons.append(
        f"energy {energy:.2f} vs target {target_energy:.2f} (+{energy_points:.2f})"
    )

    # Rule 4: acoustic fit — signed so it works for both kinds of listener.
    if likes_acoustic:
        acoustic_points = weights.acoustic * acousticness
        label = f"acoustic sound (acousticness {acousticness:.2f})"
    else:
        acoustic_points = weights.acoustic * (1 - acousticness)
        label = f"produced sound (acousticness {acousticness:.2f})"
    score += acoustic_points
    reasons.append(f"{label} (+{acoustic_points:.2f})")

    # --- Challenge 1: advanced feature rules (all opt-in) ---

    # Rule 5: detailed mood-tag overlap (partial credit, scaled by how many of the
    # user's desired tags the song carries).
    if desired_mood_tags:
        song_tags = mood_tags or []
        overlap = [tag for tag in song_tags if tag in desired_mood_tags]
        if overlap:
            tag_points = weights.mood_tags * (len(overlap) / len(desired_mood_tags))
            tag_points = min(tag_points, weights.mood_tags)
            score += tag_points
            reasons.append(f"mood tags {'/'.join(overlap)} (+{tag_points:.2f})")

    # Rule 6: release-decade match (nostalgia targeting).
    if target_decade is not None and release_decade is not None and release_decade == target_decade:
        score += weights.decade
        reasons.append(f"decade match: {release_decade}s (+{weights.decade:.2f})")

    # Rule 7: popularity preference — chase hits, or dig for hidden gems.
    if popularity_pref and popularity is not None:
        if popularity_pref == "popular":
            pop_points = weights.popularity * (popularity / 100)
            pop_label = f"popular ({popularity}/100)"
        else:  # "obscure" — reward less popular tracks (discovery mode)
            pop_points = weights.popularity * (1 - popularity / 100)
            pop_label = f"under-the-radar ({popularity}/100)"
        score += pop_points
        reasons.append(f"{pop_label} (+{pop_points:.2f})")

    # Rule 8: explicit-content filter — a penalty, not a hard block.
    if avoid_explicit and explicit:
        score -= weights.explicit_penalty
        reasons.append(f"explicit content (-{weights.explicit_penalty:.2f})")

    return score, reasons


def score_song(user_prefs: Dict, song: Dict, strategy: str = DEFAULT_STRATEGY) -> Tuple[float, List[str]]:
    """
    Scores a single song (dict) against user preferences (dict) under a strategy.
    Required by recommend_songs() and src/main.py

    Expected user_prefs keys: "genre", "mood", "energy", and optionally
    "likes_acoustic", "decade", "mood_tags", "popularity" ("popular"/"obscure"),
    and "avoid_explicit".
    """
    return _score_features(
        fav_genre=user_prefs.get("genre"),
        fav_mood=user_prefs.get("mood"),
        target_energy=user_prefs.get("energy", 0.0),
        likes_acoustic=user_prefs.get("likes_acoustic", False),
        genre=song["genre"],
        mood=song["mood"],
        energy=song["energy"],
        acousticness=song["acousticness"],
        weights=get_weights(strategy),
        target_decade=user_prefs.get("decade"),
        desired_mood_tags=user_prefs.get("mood_tags"),
        popularity_pref=user_prefs.get("popularity"),
        avoid_explicit=user_prefs.get("avoid_explicit", False),
        release_decade=song.get("release_decade"),
        mood_tags=song.get("mood_tags"),
        popularity=song.get("popularity"),
        explicit=song.get("explicit", False),
    )


# ---------------------------------------------------------------------------
# Challenge 3: diversity / fairness re-ranking
# ---------------------------------------------------------------------------
def _apply_diversity(
    scored: List[list],
    k: int,
    artist_penalty: float = 0.6,
    genre_penalty: float = 0.3,
) -> List[list]:
    """
    Greedily pick the top k while discouraging repeats.

    Each round we take the highest-scoring candidate *after* subtracting a penalty
    for every already-chosen song that shares its artist or genre. This is a small
    MMR-style re-ranker: it keeps a strong song from being crowded out but still
    lets a truly dominant track win even with a penalty. Ties break by song id.

    ``scored`` is a list of ``[song_dict, score, reasons_list]``; the returned
    rows carry the *adjusted* score and a note explaining any penalty applied.
    """
    remaining = [[song, score, list(reasons)] for song, score, reasons in scored]
    selected: List[list] = []

    while remaining and len(selected) < k:
        best_i: Optional[int] = None
        best_adj = 0.0
        for i, (song, base_score, _reasons) in enumerate(remaining):
            adj = base_score
            if any(sel[0]["artist"] == song["artist"] for sel in selected):
                adj -= artist_penalty
            if any(sel[0]["genre"] == song["genre"] for sel in selected):
                adj -= genre_penalty
            if (
                best_i is None
                or adj > best_adj
                or (adj == best_adj and song["id"] < remaining[best_i][0]["id"])
            ):
                best_i, best_adj = i, adj

        song, base_score, reasons = remaining.pop(best_i)
        notes: List[str] = []
        if any(sel[0]["artist"] == song["artist"] for sel in selected):
            notes.append(f"diversity: repeat artist (-{artist_penalty:.1f})")
        if any(sel[0]["genre"] == song["genre"] for sel in selected):
            notes.append(f"diversity: repeat genre (-{genre_penalty:.1f})")
        selected.append([song, best_adj, reasons + notes])

    return selected


def recommend_songs(
    user_prefs: Dict,
    songs: List[Dict],
    k: int = 5,
    strategy: str = DEFAULT_STRATEGY,
    diversity: bool = True,
) -> List[Tuple[Dict, float, str]]:
    """
    Functional implementation of the recommendation logic.
    Required by src/main.py

    Scores every song under ``strategy``, optionally applies the diversity
    re-ranker, and returns the top k as (song_dict, score, explanation) tuples.
    """
    scored = [
        [song, *score_song(user_prefs, song, strategy=strategy)]
        for song in songs
    ]

    if diversity:
        ranked = _apply_diversity(scored, k)
    else:
        ranked = sorted(scored, key=lambda item: (-item[1], item[0]["id"]))[:k]

    return [(song, score, ", ".join(reasons)) for song, score, reasons in ranked]


def score_and_explain(user_prefs: Dict, song: Dict, strategy: str = DEFAULT_STRATEGY) -> Tuple[float, str]:
    """Helper: return (score, explanation string) for one song."""
    score, reasons = score_song(user_prefs, song, strategy=strategy)
    return score, ", ".join(reasons)


class Recommender:
    """
    OOP implementation of the recommendation logic.
    Required by tests/test_recommender.py
    """
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def _score(self, user: UserProfile, song: Song, strategy: str = DEFAULT_STRATEGY) -> Tuple[float, List[str]]:
        """Score one Song against a UserProfile, returning (score, reasons)."""
        return _score_features(
            fav_genre=user.favorite_genre,
            fav_mood=user.favorite_mood,
            target_energy=user.target_energy,
            likes_acoustic=user.likes_acoustic,
            genre=song.genre,
            mood=song.mood,
            energy=song.energy,
            acousticness=song.acousticness,
            weights=get_weights(strategy),
            target_decade=user.target_decade,
            desired_mood_tags=user.desired_mood_tags,
            popularity_pref=user.popularity_pref,
            avoid_explicit=user.avoid_explicit,
            release_decade=song.release_decade,
            mood_tags=song.mood_tags,
            popularity=song.popularity,
            explicit=song.explicit,
        )

    def recommend(self, user: UserProfile, k: int = 5, strategy: str = DEFAULT_STRATEGY) -> List[Song]:
        """Return the top k Songs ranked highest-to-lowest by score."""
        ranked = sorted(
            self.songs,
            key=lambda s: (-self._score(user, s, strategy)[0], s.id),
        )
        return ranked[:k]

    def explain_recommendation(self, user: UserProfile, song: Song, strategy: str = DEFAULT_STRATEGY) -> str:
        """Return a human-readable sentence explaining a song's score."""
        score, reasons = self._score(user, song, strategy)
        return f"Score {score:.2f} because: " + ", ".join(reasons)
