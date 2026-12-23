"""Random scramble generation using only the robot's 5 motorized faces.

Because the top (green) face has no motor, scrambles never contain a U move, so
a scramble is always reversible by the robot.  We avoid two consecutive moves on
the same face (redundant) to keep scrambles meaningful.
"""

from __future__ import annotations

import random
from typing import List, Optional, Sequence

from .cube import FACES, SUFFIXES, CubieCube, solved_cube


def random_scramble(n: int = 25, seed: Optional[int] = None) -> List[str]:
    """Return ``n`` random moves from the 5 motorized faces (no U).

    No two consecutive moves share a face.
    """
    rng = random.Random(seed)
    moves: List[str] = []
    last_face = ""
    for _ in range(n):
        face = rng.choice([f for f in FACES if f != last_face])
        moves.append(face + rng.choice(SUFFIXES))
        last_face = face
    return moves


def scramble_state(n: int = 25, seed: Optional[int] = None):
    """Return (moves, cube) for a fresh scramble applied to a solved cube."""
    moves = random_scramble(n, seed)
    cube = solved_cube().apply_sequence(moves)
    return moves, cube


def apply_to_solved(moves: Sequence[str]) -> CubieCube:
    return solved_cube().apply_sequence(moves)
