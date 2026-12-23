"""Facelet parsing and legality validation."""

import pytest

from rubik.cube import solved_cube
from rubik.facelet import FACE_TO_COLOR, FaceletError, validate


def solved_color_string():
    return "".join(FACE_TO_COLOR[c] for c in solved_cube().to_facelets())


def test_validate_solved():
    _, cube = validate(solved_color_string())
    assert cube.is_solved()


def test_validate_scrambled_matches_model():
    from rubik.scramble import random_scramble

    scramble = random_scramble(20, seed=3)
    ref = solved_cube().apply_sequence(scramble)
    color = "".join(FACE_TO_COLOR[c] for c in ref.to_facelets())
    _, cube = validate(color)
    assert cube.key() == ref.key()


@pytest.mark.parametrize(
    "mutate,desc",
    [
        (lambda s: s[:-1], "wrong length"),
        (lambda s: "Z" + s[1:], "bad symbol"),
    ],
)
def test_rejects_malformed(mutate, desc):
    with pytest.raises(FaceletError):
        validate(mutate(solved_color_string()))


def test_rejects_single_corner_twist():
    face = list(solved_cube().to_facelets())
    face[8], face[9], face[20] = face[9], face[20], face[8]  # twist URF
    color = "".join(FACE_TO_COLOR[c] for c in face)
    with pytest.raises(FaceletError):
        validate(color)


def test_rejects_two_pieces_swapped():
    face = list(solved_cube().to_facelets())
    for a, b in [(5, 7), (10, 19)]:  # swap edges UR and UF -> parity error
        face[a], face[b] = face[b], face[a]
    color = "".join(FACE_TO_COLOR[c] for c in face)
    with pytest.raises(FaceletError):
        validate(color)


def test_rejects_bad_color_count():
    s = list(solved_color_string())
    s[0] = FACE_TO_COLOR["R"]
    with pytest.raises(FaceletError):
        validate("".join(s))
