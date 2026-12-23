"""Facelet-string input, colour mapping and legality validation.

The user enters the cube state as a 54-character string of *colour* letters,
face by face in URFDLB order (U, R, F, D, L, B), each face read
left-to-right / top-to-bottom.  Colours map to logical faces per the robot's
hardware:

    G(green)  -> U (top, frozen)      W(white)  -> F (front)
    B(blue)   -> D (bottom)           Y(yellow) -> B (back)
    R(red)    -> L (left)             O(orange) -> R (right)

Face letters (U,R,F,D,L,B) are also accepted directly, so a string produced by
``CubieCube.to_facelets`` round-trips.
"""

from __future__ import annotations

from typing import List, Tuple

from .cube import CubieCube, FACE_NAMES

# Physical colour letter -> logical face letter.
COLOR_TO_FACE = {
    "G": "U",
    "R": "L",
    "W": "F",
    "B": "D",
    "O": "R",
    "Y": "B",
}
FACE_TO_COLOR = {v: k for k, v in COLOR_TO_FACE.items()}

# User input is interpreted strictly as colour letters.  (Face letters overlap
# ambiguously: colour B=blue would collide with face B=back.)
VALID_INPUT_SYMBOLS = set(COLOR_TO_FACE)


class FaceletError(ValueError):
    """Raised when a facelet string is malformed or describes an illegal cube."""


def normalize(s: str) -> str:
    """Strip whitespace and upper-case a raw facelet string."""
    return "".join(s.split()).upper()


def to_face_string(s: str) -> str:
    """Convert a 54-char colour-letter string to face letters URFDLB.

    Input uses the physical colours G,B,W,R,Y,O.  Raises FaceletError on length
    or symbol problems.
    """
    s = normalize(s)
    if len(s) != 54:
        raise FaceletError(
            f"expected 54 stickers, got {len(s)}. "
            "Enter 9 stickers per face in U,R,F,D,L,B order (colours G,B,W,R,Y,O)."
        )
    out: List[str] = []
    for i, ch in enumerate(s):
        if ch in COLOR_TO_FACE:
            out.append(COLOR_TO_FACE[ch])
        else:
            raise FaceletError(
                f"invalid sticker {ch!r} at position {i}. "
                f"Use colours {''.join(sorted(COLOR_TO_FACE))}."
            )
    return "".join(out)


CANON_ORDER = "URFDLB"  # the face order the model uses internally


def color_order_to_faces(color_order: str) -> str:
    """Translate a face order given by colours (e.g. 'GWRYOB') to faces.

    Raises FaceletError if it is not a permutation of the six colours.
    """
    color_order = "".join(color_order.split()).upper()
    if len(color_order) != 6 or set(color_order) != set(COLOR_TO_FACE):
        raise FaceletError(
            f"face order must list the 6 colours {''.join(sorted(COLOR_TO_FACE))} "
            f"once each, got {color_order!r}."
        )
    return "".join(COLOR_TO_FACE[c] for c in color_order)


def _reorder_faces(s: str, order: str) -> str:
    """Rearrange a 54-char string whose 9-sticker blocks are in ``order`` (face
    letters) into the canonical URFDLB block order."""
    order = order.upper()
    if order == CANON_ORDER:
        return s
    if len(order) != 6 or set(order) != set(CANON_ORDER):
        raise FaceletError(
            f"face order must be a permutation of {CANON_ORDER}, got {order!r}."
        )
    blocks = {order[i]: s[i * 9:(i + 1) * 9] for i in range(6)}
    return "".join(blocks[f] for f in CANON_ORDER)


def _looks_mirror_reversed(face_string: str) -> bool:
    """True if the stickers form a valid cube only under reversed corner
    handedness -- the tell-tale sign of a face read in the wrong direction."""
    from .cube import (
        CORNER_COLOR,
        CORNER_FACELET,
        EDGE_COLOR,
        EDGE_FACELET,
    )

    idx = {n: i for i, n in enumerate(FACE_NAMES)}
    col = [idx[ch] for ch in face_string]

    def cyc(t):
        return [t, (t[1], t[2], t[0]), (t[2], t[0], t[1])]

    mirror = [(a, c, b) for (a, b, c) in CORNER_COLOR]  # reversed cyclic order
    for facelets in CORNER_FACELET:
        got = tuple(col[i] for i in facelets)
        if not any(got in cyc(m) for m in mirror):
            return False
    for facelets in EDGE_FACELET:
        got = tuple(col[i] for i in facelets)
        if not any(got == ec or got == (ec[1], ec[0]) for ec in EDGE_COLOR):
            return False
    return True


def _permutation_parity(perm: List[int]) -> int:
    """Return 0 for an even permutation, 1 for odd."""
    seen = [False] * len(perm)
    parity = 0
    for i in range(len(perm)):
        if seen[i]:
            continue
        j = i
        cycle_len = 0
        while not seen[j]:
            seen[j] = True
            j = perm[j]
            cycle_len += 1
        if cycle_len % 2 == 0:
            parity ^= 1
    return parity


def validate(s: str, order: str = CANON_ORDER) -> Tuple[str, CubieCube]:
    """Validate a facelet string and return (face_string, CubieCube).

    ``order`` is the face order (face letters) the caller entered the six
    9-sticker blocks in; it defaults to the canonical URFDLB.  Use
    ``color_order_to_faces`` to build it from a colour order.

    Checks, with human-readable errors:
      * length and symbols
      * each colour appears exactly 9 times
      * centres match the expected face colours
      * pieces form a real cube (no duplicate/impossible cubies)
      * physical solvability: corner-twist %3, edge-flip %2, permutation parity
    """
    s = normalize(s)
    if len(s) != 54:
        raise FaceletError(
            f"expected 54 stickers, got {len(s)}. "
            "Enter 9 stickers per face (colours G,B,W,R,Y,O)."
        )
    s = _reorder_faces(s, order)
    face_string = to_face_string(s)

    # colour counts
    for face in FACE_NAMES:
        n = face_string.count(face)
        if n != 9:
            raise FaceletError(
                f"colour {FACE_TO_COLOR[face]} ({face}) appears {n} times, expected 9."
            )

    # centres
    for idx, face in enumerate(FACE_NAMES):
        center = face_string[idx * 9 + 4]
        if center != face:
            raise FaceletError(
                f"{face} face centre is {FACE_TO_COLOR[center]} but should be "
                f"{FACE_TO_COLOR[face]}. Check face order (U,R,F,D,L,B) and orientation."
            )

    # build cubie cube (also catches impossible single-piece colourings)
    try:
        cube = CubieCube.from_facelets(face_string)
    except ValueError as exc:
        if _looks_mirror_reversed(face_string):
            raise FaceletError(
                "this cube is valid but was read MIRROR-REVERSED (every corner is "
                "the wrong way round). You almost certainly went around one or more "
                "faces in the wrong left/right direction while reading. Re-enter it "
                "and, for each face, read left-to-right exactly as the orientation "
                "guide shows (guided entry is the safest way)."
            ) from exc
        raise FaceletError(f"illegal sticker combination: {exc}") from exc

    # every cubie used exactly once
    if sorted(cube.cp) != list(range(8)):
        raise FaceletError("a corner cubie is duplicated or missing.")
    if sorted(cube.ep) != list(range(12)):
        raise FaceletError("an edge cubie is duplicated or missing.")

    # orientation sums
    if sum(cube.co) % 3 != 0:
        raise FaceletError("corner twist is impossible (a single corner is twisted).")
    if sum(cube.eo) % 2 != 0:
        raise FaceletError("edge flip is impossible (a single edge is flipped).")

    # permutation parity must match
    if _permutation_parity(cube.cp) != _permutation_parity(cube.ep):
        raise FaceletError("permutation parity is impossible (two pieces swapped).")

    return face_string, cube
