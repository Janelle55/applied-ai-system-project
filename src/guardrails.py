"""
guardrails.py — Reliability layer for the Music Recommender.

This module wraps the core scoring/recommendation functions in recommender.py
with input validation, output validation, and logging. It is designed to be the
ACTUAL entry point main.py calls — not a side-script that runs separately from
the real system.

Usage in main.py:
    from src.guardrails import guarded_recommend_songs
    results = guarded_recommend_songs(user_prefs, songs, k=5, strategy="balanced")

If validation fails in a way that can be safely auto-corrected (e.g. energy
slightly out of range), the guardrail clamps the value, logs a warning, and
proceeds. If validation fails in a way that can't be safely corrected (e.g. an
empty song catalog, or a completely missing required field), it raises a
GuardrailError with a clear message instead of letting the system crash with a
raw KeyError/TypeError or silently return nonsense.
"""

import logging
from typing import Dict, List, Tuple, Optional

from recommender import (
    recommend_songs,
    STRATEGIES,
    DEFAULT_STRATEGY,
    get_weights,
)

# ---------------------------------------------------------------------------
# Logging setup — every guardrail decision is recorded to guardrail.log
# ---------------------------------------------------------------------------
logger = logging.getLogger("music_recommender.guardrails")
logger.setLevel(logging.INFO)

if not logger.handlers:
    file_handler = logging.FileHandler("guardrail.log")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )
    logger.addHandler(file_handler)


class GuardrailError(Exception):
    """Raised when input/output cannot be safely handled, even after correction."""
    pass


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------
REQUIRED_USER_KEYS = {"genre", "mood", "energy"}
VALID_POPULARITY_PREFS = {"popular", "obscure", None}


def validate_user_prefs(user_prefs: Dict) -> Dict:
    """
    Validates and (where safe) auto-corrects a user_prefs dict.
    Raises GuardrailError if the dict is unusable.
    Returns a cleaned copy of user_prefs.
    """
    if not isinstance(user_prefs, dict):
        raise GuardrailError(
            f"user_prefs must be a dict, got {type(user_prefs).__name__}"
        )

    missing = REQUIRED_USER_KEYS - user_prefs.keys()
    if missing:
        raise GuardrailError(f"user_prefs missing required keys: {missing}")

    cleaned = dict(user_prefs)

    # genre / mood must be non-empty strings
    for key in ("genre", "mood"):
        value = cleaned.get(key)
        if not isinstance(value, str) or not value.strip():
            raise GuardrailError(f"user_prefs['{key}'] must be a non-empty string")
        cleaned[key] = value.strip().lower()

    # energy must be a number in [0, 1] — clamp and warn instead of crashing
    energy = cleaned.get("energy")
    if not isinstance(energy, (int, float)):
        raise GuardrailError("user_prefs['energy'] must be a number")
    if energy < 0.0 or energy > 1.0:
        clamped = max(0.0, min(1.0, energy))
        logger.warning(
            f"energy={energy} out of range [0,1], clamped to {clamped}"
        )
        cleaned["energy"] = clamped

    # popularity preference must be a recognized value
    pop_pref = cleaned.get("popularity")
    if pop_pref not in VALID_POPULARITY_PREFS:
        logger.warning(
            f"popularity preference '{pop_pref}' not recognized, ignoring it"
        )
        cleaned["popularity"] = None

    return cleaned


def validate_strategy(strategy: str) -> str:
    """
    Confirms the requested strategy exists. Falls back to the default strategy
    (with a logged warning) rather than crashing on a typo'd strategy name.
    """
    if strategy not in STRATEGIES:
        logger.warning(
            f"Unknown strategy '{strategy}', falling back to '{DEFAULT_STRATEGY}'"
        )
        return DEFAULT_STRATEGY
    return strategy


def validate_songs(songs: List[Dict]) -> List[Dict]:
    """
    Filters out malformed song rows instead of letting one bad row crash the
    whole recommendation run. Logs every row that gets dropped and why.
    """
    if not songs:
        raise GuardrailError("Song catalog is empty — cannot generate recommendations")

    required_fields = {"id", "title", "artist", "genre", "mood", "energy", "acousticness"}
    valid_songs = []

    for song in songs:
        missing = required_fields - song.keys()
        if missing:
            logger.warning(f"Dropping song {song.get('id', '?')}: missing {missing}")
            continue

        energy = song.get("energy")
        acousticness = song.get("acousticness")
        if not (isinstance(energy, (int, float)) and 0.0 <= energy <= 1.0):
            logger.warning(f"Dropping song {song['id']}: invalid energy={energy}")
            continue
        if not (isinstance(acousticness, (int, float)) and 0.0 <= acousticness <= 1.0):
            logger.warning(f"Dropping song {song['id']}: invalid acousticness={acousticness}")
            continue

        valid_songs.append(song)

    if not valid_songs:
        raise GuardrailError(
            "All songs failed validation — check your CSV for malformed rows"
        )

    dropped = len(songs) - len(valid_songs)
    if dropped:
        logger.info(f"Validated songs: kept {len(valid_songs)}, dropped {dropped}")

    return valid_songs


# ---------------------------------------------------------------------------
# Output validation
# ---------------------------------------------------------------------------
def validate_output(
    results: List[Tuple[Dict, float, str]], strategy: str
) -> List[Tuple[Dict, float, str]]:
    """
    Sanity-checks the recommender's output before it reaches the user.
    A max possible score is computed from the strategy's weights (Rule 1-4 caps;
    advanced rules can add a bounded amount on top). Any score wildly outside
    that range signals a bug in the scoring logic, not a normal result.
    """
    if not results:
        logger.warning("Recommender returned zero results for a non-empty catalog")
        return results

    weights = get_weights(strategy)
    # Core recipe max (rules 1-4) + generous headroom for advanced rules (5-7)
    core_max = weights.genre + weights.mood + weights.energy + weights.acoustic
    advanced_headroom = weights.mood_tags + weights.decade + weights.popularity
    max_reasonable_score = core_max + advanced_headroom

    for song, score, _explanation in results:
        if score > max_reasonable_score + 0.01:  # small float tolerance
            logger.warning(
                f"Song {song.get('id')} scored {score:.2f}, exceeding expected "
                f"max {max_reasonable_score:.2f} for strategy '{strategy}' — "
                f"possible scoring bug"
            )
        if score < -weights.explicit_penalty - 0.01:
            logger.warning(
                f"Song {song.get('id')} scored {score:.2f}, below expected "
                f"floor — possible scoring bug"
            )

    return results


# ---------------------------------------------------------------------------
# Guarded entry point — this is what main.py should actually call
# ---------------------------------------------------------------------------
def guarded_recommend_songs(
    user_prefs: Dict,
    songs: List[Dict],
    k: int = 5,
    strategy: str = DEFAULT_STRATEGY,
    diversity: bool = True,
) -> List[Tuple[Dict, float, str]]:
    """
    Drop-in replacement for recommend_songs() that validates inputs, validates
    outputs, and logs everything it catches along the way. This is the function
    the rest of the application should call — the guardrail is not optional
    middleware, it IS the recommendation entry point.
    """
    logger.info(
        f"Recommendation request: strategy={strategy}, k={k}, diversity={diversity}"
    )

    try:
        clean_prefs = validate_user_prefs(user_prefs)
        clean_strategy = validate_strategy(strategy)
        clean_songs = validate_songs(songs)
    except GuardrailError as e:
        logger.error(f"Request rejected: {e}")
        raise

    results = recommend_songs(
        clean_prefs, clean_songs, k=k, strategy=clean_strategy, diversity=diversity
    )
    results = validate_output(results, clean_strategy)

    logger.info(f"Returned {len(results)} recommendations")
    return results