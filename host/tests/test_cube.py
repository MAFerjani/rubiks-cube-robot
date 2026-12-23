"""Correctness of the cube model and its move engine."""

import random

import pytest

from rubik.cube import (
    ALL_MOVES,
    CubieCube,
    MOVES,
    invert_sequence,
    solved_cube,
)


def test_solved_facelets():
    assert solved_cube().to_facelets() == "U" * 9 + "R" * 9 + "F" * 9 + "D" * 9 + "L" * 9 + "B" * 9


@pytest.mark.parametrize("face", list("URFDLB"))
def test_quarter_turn_order_four(face):
    c = solved_cube()
    for _ in range(4):
        c = c.apply(face)
    assert c.is_solved()


@pytest.mark.parametrize("face", list("URFDLB"))
def test_double_equals_two_quarters(face):
    assert solved_cube().apply(face + "2").key() == solved_cube().apply(face).apply(face).key()


@pytest.mark.parametrize("face", list("URFDLB"))
def test_inverse(face):
    assert solved_cube().apply(face).apply(face + "'").is_solved()


def test_sexy_move_order_six():
    c = solved_cube()
    for _ in range(6):
        c = c.apply_sequence(["R", "U", "R'", "U'"])
    assert c.is_solved()


def test_sune_order_six():
    c = solved_cube()
    for _ in range(6):
        c = c.apply_sequence(["R", "U", "R'", "U", "R", "U2", "R'"])
    assert c.is_solved()


def test_tperm_is_involution():
    tperm = ["R", "U", "R'", "U'", "R'", "F", "R2", "U'", "R'", "U'", "R", "U", "R'", "F'"]
    c = solved_cube().apply_sequence(tperm).apply_sequence(tperm)
    assert c.is_solved()


def test_facelet_roundtrip_random():
    random.seed(0)
    for _ in range(50):
        seq = [random.choice(ALL_MOVES) for _ in range(30)]
        c = solved_cube().apply_sequence(seq)
        assert CubieCube.from_facelets(c.to_facelets()).key() == c.key()


def test_scramble_inverse_returns_solved():
    random.seed(1)
    seq = [random.choice(ALL_MOVES) for _ in range(40)]
    c = solved_cube().apply_sequence(seq).apply_sequence(invert_sequence(seq))
    assert c.is_solved()


def test_restricted_move_set_excludes_u():
    assert len(MOVES) == 15
    assert all(not m.startswith("U") for m in MOVES)
