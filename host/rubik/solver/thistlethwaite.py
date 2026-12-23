"""U-free Thistlethwaite solve, driving the cube through four phases.

Phases 1, 2 and 4 use exact distance tables (gradient descent); phase 3 uses an
IDA* search guided by an admissible corner/edge heuristic.  Every move comes
from the 5 motorized faces, so no solution ever turns the frozen U face.
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from ..cube import CubieCube
from . import tables as T


def _apply(cube: CubieCube, moves: Sequence[str]) -> CubieCube:
    for m in moves:
        cube = cube.apply(m)
    return cube


# --- exact-table gradient descent (phases 1, 2, 4) ---------------------------
def _descend(coord_of, move_list, dist, start_coord) -> List[str]:
    """Follow strictly decreasing distances to the goal (coord distance 0)."""
    moves: List[str] = []
    coord = start_coord
    d = dist[coord_of(coord)]
    guard = 0
    while d > 0:
        for mv in move_list:
            nxt = coord.step(mv)
            nd = dist[coord_of(nxt)]
            if nd == d - 1:
                moves.append(mv)
                coord = nxt
                d = nd
                break
        else:  # pragma: no cover - would indicate a broken table
            raise RuntimeError("gradient descent stuck; table inconsistent")
        guard += 1
        if guard > 200:
            raise RuntimeError("gradient descent runaway")
    return moves


# lightweight coord wrappers exposing .step(move) and an index
class _EO:
    __slots__ = ("eo",)

    def __init__(self, eo):
        self.eo = eo

    def step(self, mv):
        return _EO(T.move_eo(self.eo, mv))


class _COSlice:
    __slots__ = ("co", "ep")

    def __init__(self, co, ep):
        self.co = co
        self.ep = ep

    def step(self, mv):
        return _COSlice(T.move_co(self.co, mv), T.move_ep(self.ep, mv))


class _G3:
    __slots__ = ("cp", "ep")

    def __init__(self, cp, ep):
        self.cp = cp
        self.ep = ep

    def step(self, mv):
        return _G3(T.move_cp(self.cp, mv), T.move_ep(self.ep, mv))


def _solve_phase1(cube: CubieCube) -> List[str]:
    dist = T.phase1_dist()
    return _descend(lambda c: T.eo_index(c.eo), T.PHASE1_MOVES, dist,
                    _EO(tuple(cube.eo)))


def _solve_phase2(cube: CubieCube) -> List[str]:
    dist = T.phase2_dist()
    return _descend(
        lambda c: T.co_index(c.co) * 495 + T.slice_index(c.ep),
        T.PHASE2_MOVES, dist, _COSlice(tuple(cube.co), tuple(cube.ep)),
    )


def _solve_phase4(cube: CubieCube) -> List[str]:
    t = T.phase4_tables()
    dist, cids, eids, ne = t["dist"], t["corner_ids"], t["edge_ids"], t["ne"]

    def idx(c):
        return cids[c.cp] * ne + eids[c.ep]

    return _descend(idx, T.PHASE4_MOVES, dist,
                    _G3(tuple(cube.cp), tuple(cube.ep)))


# --- phase 3: IDA* toward G3 membership --------------------------------------
def _solve_phase3(cube: CubieCube) -> List[str]:
    cdist = T.phase3_corner_dist()
    edist = T.phase3_edge_dist()

    def h(cp, ep):
        return max(cdist[T.corner_index(cp)], edist[T.edge_arr_index(ep)])

    start_cp = tuple(cube.cp)
    start_ep = tuple(cube.ep)

    def is_goal(cp, ep):
        return cdist[T.corner_index(cp)] == 0 and edist[T.edge_arr_index(ep)] == 0

    path: List[str] = []

    def dfs(cp, ep, g, bound, last_face):
        f = g + h(cp, ep)
        if f > bound:
            return f
        if is_goal(cp, ep):
            return -1  # found
        nxt_min = 1 << 30
        for mv in T.PHASE3_MOVES:
            if mv[0] == last_face:
                continue  # never two moves on the same face in a row
            ncp = T.move_cp(cp, mv)
            nep = T.move_ep(ep, mv)
            path.append(mv)
            t = dfs(ncp, nep, g + 1, bound, mv[0])
            if t == -1:
                return -1
            if t < nxt_min:
                nxt_min = t
            path.pop()
        return nxt_min

    bound = h(start_cp, start_ep)
    while True:
        t = dfs(start_cp, start_ep, 0, bound, "")
        if t == -1:
            return list(path)
        if t == 1 << 30:  # pragma: no cover
            raise RuntimeError("phase 3 search exhausted")
        bound = t


def _cleanup(moves: List[str]) -> List[str]:
    """Merge consecutive same-face moves (e.g. R R -> R2, R R' -> nothing)."""
    amount = {"": 1, "2": 2, "'": 3}
    suffix = {0: None, 1: "", 2: "2", 3: "'"}
    out: List[str] = []
    for mv in moves:
        face, suf = mv[0], mv[1:]
        if out and out[-1][0] == face:
            total = (amount[out[-1][1:]] + amount[suf]) % 4
            out.pop()
            s = suffix[total]
            if s is not None:
                out.append(face + s)
        else:
            out.append(mv)
    return out


def solve(cube: CubieCube, cleanup: bool = True) -> List[str]:
    """Return a U-free solution (list of moves) that solves ``cube``."""
    if cube.is_solved():
        return []
    sol: List[str] = []
    c = cube
    for phase in (_solve_phase1, _solve_phase2, _solve_phase3, _solve_phase4):
        mv = phase(c)
        sol.extend(mv)
        c = _apply(c, mv)
    if not c.is_solved():  # pragma: no cover - safety net
        raise RuntimeError("solver produced an incorrect solution")
    return _cleanup(sol) if cleanup else sol
