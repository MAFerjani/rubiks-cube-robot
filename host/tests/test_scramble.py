"""Scramble generator produces robot-legal sequences."""

from rubik.scramble import random_scramble


def test_scramble_has_no_u_and_no_repeats():
    for seed in range(20):
        moves = random_scramble(30, seed=seed)
        assert len(moves) == 30
        assert all(not m.startswith("U") for m in moves)
        faces = [m[0] for m in moves]
        assert all(faces[i] != faces[i + 1] for i in range(len(faces) - 1))


def test_scramble_is_deterministic_with_seed():
    assert random_scramble(15, seed=42) == random_scramble(15, seed=42)
