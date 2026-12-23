"""Solve a cube whose centre pieces are missing / any colour.

With the centres gone, only the 8 corners and 12 edges matter, and the cube is
"solved" when every face's 8 non-centre stickers are uniform.  We recover a
consistent colour scheme from the pieces themselves (the centres are never
read), then solve with the normal U-free solver.  The top (U) position is still
frozen, so the solution only uses the 5 motorized faces.
"""

from __future__ import annotations

from collections import Counter
from typing import List, Tuple

from .cube import CubieCube, FACE_NAMES, solved_cube
from .facelet import (
    FaceletError,
    _permutation_parity,
    _reorder_faces,
    normalize,
)
from .solver import solve

CENTER_POS = {4, 13, 22, 31, 40, 49}
COLORS = ["G", "R", "W", "B", "O", "Y"]
OPP = {"G": "B", "B": "G", "W": "Y", "Y": "W", "R": "O", "O": "R"}


def _candidate_schemes():
    """All colour->position schemes (both handedness), opposite pairs opposite."""
    out = []
    for cu in COLORS:
        for cf in COLORS:
            if cf == cu or cf == OPP[cu]:
                continue
            for cr in COLORS:
                if cr in (cu, OPP[cu], cf, OPP[cf]):
                    continue
                out.append({"U": cu, "D": OPP[cu], "F": cf,
                            "B": OPP[cf], "R": cr, "L": OPP[cr]})
    return out


def _is_solvable(cube: CubieCube) -> bool:
    return (
        sorted(cube.cp) == list(range(8))
        and sorted(cube.ep) == list(range(12))
        and sum(cube.co) % 3 == 0
        and sum(cube.eo) % 2 == 0
        and _permutation_parity(cube.cp) == _permutation_parity(cube.ep)
    )


def solve_ignoring_centers(
    state: str, block_order: str = "UFRBLD"
) -> Tuple[List[str], CubieCube]:
    """Return (moves, filled_cube) solving ``state`` with centres ignored.

    ``state`` is 54 stickers; the 6 centre stickers may be any character.
    ``block_order`` is the face order (by position) the blocks were entered in;
    the default is top, front, right, back, left, bottom.
    """
    s = normalize(state)
    if len(s) != 54:
        raise FaceletError(
            f"expected 54 stickers, got {len(s)} (centres may be any letter)."
        )
    s = _reorder_faces(s, block_order)

    noncenter = [i for i in range(54) if i not in CENTER_POS]
    counts = Counter(s[i] for i in noncenter)
    bad = [c for c in counts if c not in COLORS]
    if bad:
        raise FaceletError(f"invalid colour(s): {' '.join(sorted(bad))}. Use G W R Y O B.")
    for c in COLORS:
        if counts[c] != 8:
            raise FaceletError(
                f"colour {c} appears {counts[c]} times among the non-centre "
                f"stickers; expected 8 (each colour has 8 corner/edge stickers)."
            )

    for scheme in _candidate_schemes():
        col2face = {color: pos for pos, color in scheme.items()}
        face = [None] * 54
        ok = True
        for i in range(54):
            if i in CENTER_POS:
                face[i] = FACE_NAMES[i // 9]
            else:
                f = col2face.get(s[i])
                if f is None:
                    ok = False
                    break
                face[i] = f
        if not ok:
            continue
        try:
            cube = CubieCube.from_facelets("".join(face))
        except ValueError:
            continue
        if not _is_solvable(cube):
            continue
        moves = solve(cube)
        return moves, cube

    raise FaceletError(
        "couldn't read these stickers as a solvable set of corner/edge pieces. "
        "Re-check the readings (a face may be mirror-reversed)."
    )
