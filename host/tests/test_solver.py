"""Solver correctness: every solution solves the cube and never turns U.

The first run builds pruning tables (a couple of minutes); later runs load the
cached tables and are fast.
"""

import random

import pytest

from rubik.cube import ALL_MOVES, solved_cube
from rubik.scramble import random_scramble
from rubik.solver import solve, solve_reverse


def _assert_valid_solution(cube, moves):
    assert cube.apply_sequence(moves).is_solved()
    assert all(not m.startswith("U") for m in moves), f"U move in {moves}"


def test_solve_solved_cube_is_empty():
    assert solve(solved_cube()) == []


@pytest.mark.parametrize("seed", range(25))
def test_solve_arbitrary_states(seed):
    # Scramble with all six faces (a real user could hand us any legal state).
    rng = random.Random(seed)
    seq = [rng.choice(ALL_MOVES) for _ in range(30)]
    cube = solved_cube().apply_sequence(seq)
    _assert_valid_solution(cube, solve(cube))


def test_solve_length_reasonable():
    rng = random.Random(99)
    lengths = []
    for _ in range(30):
        seq = [rng.choice(ALL_MOVES) for _ in range(30)]
        cube = solved_cube().apply_sequence(seq)
        moves = solve(cube)
        _assert_valid_solution(cube, moves)
        lengths.append(len(moves))
    # Thistlethwaite with cleanup comfortably stays well under 50 HTM.
    assert max(lengths) <= 45


def test_reverse_scramble_solution():
    scramble = random_scramble(25, seed=7)
    cube = solved_cube().apply_sequence(scramble)
    _assert_valid_solution(cube, solve_reverse(scramble))
