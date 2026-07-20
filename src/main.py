"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

from recommender import load_songs, recommend_songs


def print_recommendations(user_prefs: dict, recommendations: list) -> None:
    """Render the ranked recommendations as a clean terminal report."""
    profile = ", ".join(f"{key}={value}" for key, value in user_prefs.items())

    print()
    print("=" * 60)
    print("  🎵 TOP RECOMMENDATIONS")
    print("=" * 60)
    print(f"  User profile: {profile}")
    print("-" * 60)

    for rank, (song, score, explanation) in enumerate(recommendations, start=1):
        print(f"\n  {rank}. {song['title']} — {song['artist']}")
        print(f"     Score: {score:.2f} / 5.00")
        print("     Reasons:")
        for reason in explanation.split(", "):
            print(f"       • {reason}")

    print("\n" + "=" * 60)


def main() -> None:
    songs = load_songs("data/songs.csv")

    # Starter example profile
    user_prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}

    recommendations = recommend_songs(user_prefs, songs, k=5)

    print_recommendations(user_prefs, recommendations)


if __name__ == "__main__":
    main()
