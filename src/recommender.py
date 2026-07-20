import csv
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class Song:
    """
    Represents a song and its attributes.
    Required by tests/test_recommender.py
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

@dataclass
class UserProfile:
    """
    Represents a user's taste preferences.
    Required by tests/test_recommender.py
    """
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: bool

class Recommender:
    """
    OOP implementation of the recommendation logic.
    Required by tests/test_recommender.py
    """
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def _score(self, user: UserProfile, song: Song) -> Tuple[float, List[str]]:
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
        )

    def recommend(self, user: UserProfile, k: int = 5) -> List[Song]:
        """Return the top k Songs ranked highest-to-lowest by score."""
        ranked = sorted(
            self.songs,
            key=lambda s: (-self._score(user, s)[0], s.id),
        )
        return ranked[:k]

    def explain_recommendation(self, user: UserProfile, song: Song) -> str:
        """Return a human-readable sentence explaining a song's score."""
        score, reasons = self._score(user, song)
        return f"Score {score:.2f} because: " + ", ".join(reasons)

def load_songs(csv_path: str) -> List[Dict]:
    """
    Loads songs from a CSV file into a list of dictionaries.

    Every row in the CSV is text, so the numeric columns are converted to their
    proper Python types:
      - ``id`` and ``tempo_bpm`` become ``int``
      - ``energy``, ``valence``, ``danceability`` and ``acousticness`` become ``float``
    The remaining columns (``title``, ``artist``, ``genre``, ``mood``) stay as strings.

    Required by src/main.py
    """
    int_fields = {"id", "tempo_bpm"}
    float_fields = {"energy", "valence", "danceability", "acousticness"}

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
                else:
                    song[key] = value
            songs.append(song)

    print(f"Loaded songs: {len(songs)}")
    return songs

# Point weights for the finalized Algorithm Recipe (see README "How a score is
# computed"). Genre counts twice as much as mood; the two numeric signals top out
# at 1.0 each, so no numeric dimension can outweigh a real genre match.
GENRE_WEIGHT = 2.0
MOOD_WEIGHT = 1.0
ENERGY_WEIGHT = 1.0
ACOUSTIC_WEIGHT = 1.0


def _score_features(
    fav_genre: str,
    fav_mood: str,
    target_energy: float,
    likes_acoustic: bool,
    genre: str,
    mood: str,
    energy: float,
    acousticness: float,
) -> Tuple[float, List[str]]:
    """
    Core scoring logic shared by score_song() (dicts) and Recommender (objects).
    Returns (score, reasons) where reasons explains which rules fired.
    """
    score = 0.0
    reasons: List[str] = []

    # Rule 1: exact genre match (+2.0) — the strongest single signal.
    if genre == fav_genre:
        score += GENRE_WEIGHT
        reasons.append(f"genre match: {genre} (+{GENRE_WEIGHT:.1f})")

    # Rule 2: exact mood match (+1.0) — half the weight of genre.
    if mood == fav_mood:
        score += MOOD_WEIGHT
        reasons.append(f"mood match: {mood} (+{MOOD_WEIGHT:.1f})")

    # Rule 3: energy similarity — graded by closeness to the target.
    energy_points = ENERGY_WEIGHT * (1 - abs(target_energy - energy))
    score += energy_points
    reasons.append(
        f"energy {energy:.2f} vs target {target_energy:.2f} (+{energy_points:.2f})"
    )

    # Rule 4: acoustic fit — signed so it works for both kinds of listener.
    if likes_acoustic:
        acoustic_points = ACOUSTIC_WEIGHT * acousticness
        label = f"acoustic sound (acousticness {acousticness:.2f})"
    else:
        acoustic_points = ACOUSTIC_WEIGHT * (1 - acousticness)
        label = f"produced sound (acousticness {acousticness:.2f})"
    score += acoustic_points
    reasons.append(f"{label} (+{acoustic_points:.2f})")

    return score, reasons


def score_song(user_prefs: Dict, song: Dict) -> Tuple[float, List[str]]:
    """
    Scores a single song (dict) against user preferences (dict).
    Required by recommend_songs() and src/main.py

    Expected user_prefs keys: "genre", "mood", "energy", and optionally
    "likes_acoustic" (defaults to False if absent).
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
    )


def recommend_songs(user_prefs: Dict, songs: List[Dict], k: int = 5) -> List[Tuple[Dict, float, str]]:
    """
    Functional implementation of the recommendation logic.
    Required by src/main.py

    Scores every song, sorts high-to-low, and returns the top k as
    (song_dict, score, explanation) tuples.
    """
    # Score every song once, building (song, score, explanation) tuples.
    scored = [
        (song, *score_and_explain(user_prefs, song))
        for song in songs
    ]

    # Rank by score descending; break ties by song id for a stable order.
    ranked = sorted(scored, key=lambda item: (-item[1], item[0]["id"]))
    return ranked[:k]


def score_and_explain(user_prefs: Dict, song: Dict) -> Tuple[float, str]:
    """Helper: return (score, explanation string) for one song."""
    score, reasons = score_song(user_prefs, song)
    return score, ", ".join(reasons)
