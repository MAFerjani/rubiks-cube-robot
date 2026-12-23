"""Cubie-level Rubik's cube model.

State is represented the Kociemba way, with four arrays:

    cp[8]  corner permutation   (which corner cubie sits at each of the 8 slots)
    co[8]  corner orientation   (twist 0..2 of the cubie at each slot)
    ep[12] edge permutation     (which edge cubie sits at each of the 12 slots)
    eo[12] edge orientation     (flip 0..1 of the cubie at each slot)

Slots/cubies use the standard URFDLB ordering:

    corners: URF UFL ULB UBR DFR DLF DBL DRB   (indices 0..7)
    edges:   UR UF UL UB DR DF DL DB FR FL BL BR (indices 0..11)

Facelets are indexed 0..53 in URFDLB face order (U,R,F,D,L,B), each face read
left-to-right, top-to-bottom.

Moves are the six clockwise quarter turns U,R,F,D,L,B (as seen looking at that
face).  ``FACES`` / ``MOVES`` below expose the restricted set the robot can
actually perform (everything except U — the frozen green top).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

# --- Corner and edge slot indices --------------------------------------------

URF, UFL, ULB, UBR, DFR, DLF, DBL, DRB = range(8)
UR, UF, UL, UB, DR, DF, DL, DB, FR, FL, BL, BR = range(12)

# --- Facelet layout ----------------------------------------------------------
# Index of the first facelet of each face in the 54-char string.
U, R, F, D, L, B = 0, 9, 18, 27, 36, 45
FACE_NAMES = ("U", "R", "F", "D", "L", "B")

# The 3 facelets making up each corner cubie, in orientation-0 order
# (U/D facelet first).  Kociemba's cornerFacelet table.
CORNER_FACELET: Tuple[Tuple[int, int, int], ...] = (
    (8, 9, 20),    # URF: U9 R1 F3
    (6, 18, 38),   # UFL: U7 F1 L3
    (0, 36, 47),   # ULB: U1 L1 B3
    (2, 45, 11),   # UBR: U3 B1 R3
    (29, 26, 15),  # DFR: D3 F9 R7
    (27, 44, 24),  # DLF: D1 L9 F7
    (33, 53, 42),  # DBL: D7 B9 L7
    (35, 17, 51),  # DRB: D9 R9 B7
)

# The 2 facelets making up each edge cubie, in orientation-0 order.
EDGE_FACELET: Tuple[Tuple[int, int], ...] = (
    (5, 10),   # UR: U6 R2
    (7, 19),   # UF: U8 F2
    (3, 37),   # UL: U4 L2
    (1, 46),   # UB: U2 B2
    (32, 16),  # DR: D6 R8
    (28, 25),  # DF: D2 F8
    (30, 43),  # DL: D4 L8
    (34, 52),  # DB: D8 B8
    (23, 12),  # FR: F6 R4
    (21, 41),  # FL: F4 L6
    (50, 39),  # BL: B6 L4
    (48, 14),  # BR: B4 R6
)

# The face-colour (0..5 == U,R,F,D,L,B) of each facelet position of a corner /
# edge in orientation 0.  Derived directly from the facelet tables above.
CORNER_COLOR: Tuple[Tuple[int, int, int], ...] = (
    (0, 1, 2),  # URF
    (0, 2, 4),  # UFL
    (0, 4, 5),  # ULB
    (0, 5, 1),  # UBR
    (3, 2, 1),  # DFR
    (3, 4, 2),  # DLF
    (3, 5, 4),  # DBL
    (3, 1, 5),  # DRB
)
EDGE_COLOR: Tuple[Tuple[int, int], ...] = (
    (0, 1),  # UR
    (0, 2),  # UF
    (0, 4),  # UL
    (0, 5),  # UB
    (3, 1),  # DR
    (3, 2),  # DF
    (3, 4),  # DL
    (3, 5),  # DB
    (2, 1),  # FR
    (2, 4),  # FL
    (5, 4),  # BL
    (5, 1),  # BR
)


@dataclass
class CubieCube:
    cp: List[int] = field(default_factory=lambda: list(range(8)))
    co: List[int] = field(default_factory=lambda: [0] * 8)
    ep: List[int] = field(default_factory=lambda: list(range(12)))
    eo: List[int] = field(default_factory=lambda: [0] * 12)

    def copy(self) -> "CubieCube":
        return CubieCube(self.cp[:], self.co[:], self.ep[:], self.eo[:])

    def key(self) -> Tuple[int, ...]:
        """Hashable canonical key for the full state."""
        return tuple(self.cp) + tuple(self.co) + tuple(self.ep) + tuple(self.eo)

    def is_solved(self) -> bool:
        return (
            self.cp == list(range(8))
            and self.co == [0] * 8
            and self.ep == list(range(12))
            and self.eo == [0] * 12
        )

    # -- group operations -----------------------------------------------------
    def multiply(self, other: "CubieCube") -> "CubieCube":
        """Return self * other (apply ``other`` as a move on top of ``self``)."""
        res = CubieCube([0] * 8, [0] * 8, [0] * 12, [0] * 12)
        for i in range(8):
            res.cp[i] = self.cp[other.cp[i]]
            res.co[i] = (self.co[other.cp[i]] + other.co[i]) % 3
        for i in range(12):
            res.ep[i] = self.ep[other.ep[i]]
            res.eo[i] = (self.eo[other.ep[i]] + other.eo[i]) % 2
        return res

    def apply(self, move_name: str) -> "CubieCube":
        """Return a new cube with ``move_name`` (e.g. 'R', "F'", 'D2') applied."""
        return self.multiply(MOVE_CUBES[move_name])

    def apply_sequence(self, moves: Sequence[str]) -> "CubieCube":
        cube = self
        for m in moves:
            cube = cube.apply(m)
        return cube

    # -- facelet conversion ---------------------------------------------------
    def to_facelets(self) -> str:
        """Return the 54-char facelet string using face letters U,R,F,D,L,B."""
        facelets = [""] * 54
        for i in range(8):
            c = self.cp[i]
            ori = self.co[i]
            for k in range(3):
                facelets[CORNER_FACELET[i][(k + ori) % 3]] = FACE_NAMES[
                    CORNER_COLOR[c][k]
                ]
        for i in range(12):
            e = self.ep[i]
            ori = self.eo[i]
            for k in range(2):
                facelets[EDGE_FACELET[i][(k + ori) % 2]] = FACE_NAMES[
                    EDGE_COLOR[e][k]
                ]
        # centres
        for face_idx, start in enumerate((U, R, F, D, L, B)):
            facelets[start + 4] = FACE_NAMES[face_idx]
        return "".join(facelets)

    @classmethod
    def from_facelets(cls, s: str) -> "CubieCube":
        """Build a cube from a 54-char facelet string of face letters URFDLB.

        Raises ValueError if the stickers do not form a valid cube colouring
        (the deeper legality check lives in facelet.py).
        """
        if len(s) != 54:
            raise ValueError(f"facelet string must be 54 chars, got {len(s)}")
        face_of = {name: idx for idx, name in enumerate(FACE_NAMES)}
        try:
            colors = [face_of[ch] for ch in s]
        except KeyError as exc:
            raise ValueError(f"invalid facelet symbol: {exc.args[0]!r}") from exc

        cube = cls([-1] * 8, [0] * 8, [-1] * 12, [0] * 12)

        # corners
        for i in range(8):
            facelet_colors = [colors[f] for f in CORNER_FACELET[i]]
            # The U/D facelet of this slot is whichever sticker is coloured
            # U(0) or D(3); its position in the triple gives the orientation.
            for ori in range(3):
                if facelet_colors[ori] in (0, 3):
                    break
            else:
                raise ValueError(f"corner slot {i} has no U/D sticker")
            c1 = facelet_colors[ori]
            c2 = facelet_colors[(ori + 1) % 3]
            c3 = facelet_colors[(ori + 2) % 3]
            for c in range(8):
                if CORNER_COLOR[c] == (c1, c2, c3):
                    cube.cp[i] = c
                    cube.co[i] = ori
                    break
            else:
                raise ValueError(f"corner slot {i} has invalid colours")

        # edges
        for i in range(12):
            fc = [colors[f] for f in EDGE_FACELET[i]]
            found = False
            for e in range(12):
                if EDGE_COLOR[e] == (fc[0], fc[1]):
                    cube.ep[i] = e
                    cube.eo[i] = 0
                    found = True
                    break
                if EDGE_COLOR[e] == (fc[1], fc[0]):
                    cube.ep[i] = e
                    cube.eo[i] = 1
                    found = True
                    break
            if not found:
                raise ValueError(f"edge slot {i} has invalid colours")

        return cube


# --- Basic move definitions (clockwise quarter turns) ------------------------
# Standard Kociemba move cubes.

def _mc(cp, co, ep, eo) -> CubieCube:
    return CubieCube(list(cp), list(co), list(ep), list(eo))


_BASIC: Dict[str, CubieCube] = {
    "U": _mc(
        [UBR, URF, UFL, ULB, DFR, DLF, DBL, DRB],
        [0, 0, 0, 0, 0, 0, 0, 0],
        [UB, UR, UF, UL, DR, DF, DL, DB, FR, FL, BL, BR],
        [0] * 12,
    ),
    "R": _mc(
        [DFR, UFL, ULB, URF, DRB, DLF, DBL, UBR],
        [2, 0, 0, 1, 1, 0, 0, 2],
        [FR, UF, UL, UB, BR, DF, DL, DB, DR, FL, BL, UR],
        [0] * 12,
    ),
    "F": _mc(
        [UFL, DLF, ULB, UBR, URF, DFR, DBL, DRB],
        [1, 2, 0, 0, 2, 1, 0, 0],
        [UR, FL, UL, UB, DR, FR, DL, DB, UF, DF, BL, BR],
        [0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0, 0],
    ),
    "D": _mc(
        [URF, UFL, ULB, UBR, DLF, DBL, DRB, DFR],
        [0, 0, 0, 0, 0, 0, 0, 0],
        [UR, UF, UL, UB, DF, DL, DB, DR, FR, FL, BL, BR],
        [0] * 12,
    ),
    "L": _mc(
        [URF, ULB, DBL, UBR, DFR, UFL, DLF, DRB],
        [0, 1, 2, 0, 0, 2, 1, 0],
        [UR, UF, BL, UB, DR, DF, FL, DB, FR, UL, DL, BR],
        [0] * 12,
    ),
    "B": _mc(
        [URF, UFL, UBR, DRB, DFR, DLF, ULB, DBL],
        [0, 0, 1, 2, 0, 0, 2, 1],
        [UR, UF, UL, BR, DR, DF, DL, BL, FR, FL, UB, DB],
        [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1],
    ),
}

# The face the robot cannot turn (top / green).
FROZEN_FACE = "U"

# Faces the robot can turn.
FACES: Tuple[str, ...] = tuple(f for f in FACE_NAMES if f != FROZEN_FACE)

# All 18 moves and the restricted 15-move set (no U turns).
SUFFIXES = ("", "2", "'")


def _build_move_cubes() -> Dict[str, CubieCube]:
    cubes: Dict[str, CubieCube] = {}
    for face, base in _BASIC.items():
        cubes[face] = base
        cubes[face + "2"] = base.multiply(base)
        cubes[face + "'"] = base.multiply(base).multiply(base)
    return cubes


MOVE_CUBES: Dict[str, CubieCube] = _build_move_cubes()

ALL_MOVES: Tuple[str, ...] = tuple(
    f + s for f in FACE_NAMES for s in SUFFIXES
)
MOVES: Tuple[str, ...] = tuple(
    f + s for f in FACES for s in SUFFIXES
)  # restricted 15-move set


def invert_move(move: str) -> str:
    """Return the inverse of a single move ("R" -> "R'", "R2" -> "R2")."""
    if move.endswith("2"):
        return move
    if move.endswith("'"):
        return move[:-1]
    return move + "'"


def invert_sequence(moves: Sequence[str]) -> List[str]:
    """Return the sequence that undoes ``moves``."""
    return [invert_move(m) for m in reversed(moves)]


def solved_cube() -> CubieCube:
    return CubieCube()


SOLVED_FACELETS = solved_cube().to_facelets()
