"""Coordinates and pruning tables for the U-free Thistlethwaite solver.

Four phases progressively confine the cube to smaller subgroups, using only the
robot's 5 motorized faces (no U):

  Phase 1  -> edge orientation solved            (moves: all 15)
  Phase 2  -> corner orientation + E-slice edges (moves: D*, L*, R*, F2, B2)
  Phase 3  -> corners & edges in the double-turn  (moves: D*, L2, R2, F2, B2)
              group G3
  Phase 4  -> solved, within G3                   (moves: D2, L2, R2, F2, B2)

Every coordinate below transforms as a deterministic function of itself under a
move (orientation/permutation of a slot depends only on where the move pulls
that slot from), so tables are built by BFS purely in coordinate space.

Correctness of the phase targets was verified empirically (see the project
notes): the U-free move sets reach every coordinate value, and
|G3| = 96 (corner perms) * 6912 (edge arrangements), so reaching both the corner
and edge sub-goals of phase 3 is exactly G3 membership.

Tables are cached to ``tables/`` as pickles; first run builds them (a couple of
minutes) and later runs load instantly.
"""

from __future__ import annotations

import os
import pickle
from array import array
from collections import deque
from math import comb
from typing import Dict, List, Sequence, Tuple

from ..cube import MOVE_CUBES

_TABLE_DIR = os.path.join(os.path.dirname(__file__), "tables")

# --- Move sets per phase (names) --------------------------------------------
PHASE1_MOVES = [f + s for f in "DLRFB" for s in ("", "2", "'")]          # 15
PHASE2_MOVES = [f + s for f in "DLR" for s in ("", "2", "'")] + ["F2", "B2"]  # 11
PHASE3_MOVES = ["D", "D2", "D'", "L2", "R2", "F2", "B2"]                  # 7
PHASE4_MOVES = ["D2", "L2", "R2", "F2", "B2"]                            # 5

# Raw permutation/orientation arrays for each move, for fast coord transitions.
_MP = {
    name: (m.cp, m.co, m.ep, m.eo) for name, m in MOVE_CUBES.items()
}

SLICE_CUBIES = (8, 9, 10, 11)   # FR, FL, BL, BR
SLICE_SLOTS = (8, 9, 10, 11)


# --- coordinate transition primitives ---------------------------------------
def move_eo(eo: Tuple[int, ...], name: str) -> Tuple[int, ...]:
    _, _, mep, meo = _MP[name]
    return tuple(eo[mep[i]] ^ meo[i] for i in range(12))


def move_co(co: Tuple[int, ...], name: str) -> Tuple[int, ...]:
    mcp, mco, _, _ = _MP[name]
    return tuple((co[mcp[i]] + mco[i]) % 3 for i in range(8))


def move_cp(cp: Tuple[int, ...], name: str) -> Tuple[int, ...]:
    mcp = _MP[name][0]
    return tuple(cp[mcp[i]] for i in range(8))


def move_ep(ep: Tuple[int, ...], name: str) -> Tuple[int, ...]:
    mep = _MP[name][2]
    return tuple(ep[mep[i]] for i in range(12))


# --- indexers ----------------------------------------------------------------
def eo_index(eo: Sequence[int]) -> int:
    idx = 0
    for i in range(11):
        idx |= eo[i] << i
    return idx


def co_index(co: Sequence[int]) -> int:
    idx = 0
    for i in range(7):
        idx = idx * 3 + co[i]
    return idx


def slice_index(ep: Sequence[int]) -> int:
    """Rank of the set of slots that hold the 4 slice cubies (0..494)."""
    positions = [i for i in range(12) if ep[i] in SLICE_CUBIES]
    idx = 0
    for k, p in enumerate(positions):
        idx += comb(p, k + 1)
    return idx


def _rank_perm(seq: Sequence[int]) -> int:
    """Lehmer-code rank of a permutation (values may be any distinct ints)."""
    n = len(seq)
    r = 0
    for i in range(n):
        r *= (n - i)
        r += sum(1 for j in range(i + 1, n) if seq[j] < seq[i])
    return r


def corner_index(cp: Sequence[int]) -> int:
    return _rank_perm(cp)  # 0..40319


def edge_arr_index(ep: Sequence[int]) -> int:
    """Index of (non-slice edge perm) x (slice edge perm); valid in G2."""
    ns = [ep[i] for i in range(8)]
    sl = [ep[i] for i in range(8, 12)]
    return _rank_perm(ns) * 24 + _rank_perm(sl)


# --- goal states -------------------------------------------------------------
_SOLVED_EO = tuple([0] * 12)
_SOLVED_CO = tuple([0] * 8)
_SOLVED_EP = tuple(range(12))
_SOLVED_CP = tuple(range(8))


# --- generic coordinate BFS (multi-source, over a move set) ------------------
def _bfs(
    starts: List[Tuple],
    move_fn,
    index_fn,
    size: int,
    moves: Sequence[str],
) -> array:
    """Return a byte array of BFS distances from ``starts`` covering ``size``."""
    dist = array("B", [255] * size)
    q: deque = deque()
    for s in starts:
        i = index_fn(s)
        if dist[i] == 255:
            dist[i] = 0
            q.append(s)
    while q:
        cur = q.popleft()
        d = dist[index_fn(cur)]
        for mv in moves:
            nxt = move_fn(cur, mv)
            ni = index_fn(nxt)
            if dist[ni] == 255:
                dist[ni] = d + 1
                q.append(nxt)
    return dist


# --- G3 corner/edge sets (for phase-4 indexing and phase-3 goals) ------------
_g3_cache = None


def _g3_sets():
    """Enumerate G3: return (corner_perms set, edge_arrs set)."""
    global _g3_cache
    if _g3_cache is not None:
        return _g3_cache
    from ..cube import solved_cube

    seen = {solved_cube().key()}
    q = deque([solved_cube()])
    corners = set()
    edges = set()
    while q:
        c = q.popleft()
        corners.add(tuple(c.cp))
        edges.add(tuple(c.ep))
        for mv in PHASE4_MOVES:
            n = c.multiply(MOVE_CUBES[mv])
            k = n.key()
            if k not in seen:
                seen.add(k)
                q.append(n)
    _g3_cache = (corners, edges)
    return _g3_cache


# --- cached table access -----------------------------------------------------
_cache: Dict[str, object] = {}


def _load_or_build(name: str, builder):
    if name in _cache:
        return _cache[name]
    os.makedirs(_TABLE_DIR, exist_ok=True)
    path = os.path.join(_TABLE_DIR, name + ".pkl")
    if os.path.exists(path):
        with open(path, "rb") as fh:
            obj = pickle.load(fh)
    else:
        obj = builder()
        with open(path, "wb") as fh:
            pickle.dump(obj, fh, protocol=pickle.HIGHEST_PROTOCOL)
    _cache[name] = obj
    return obj


# Phase 1: EO distance (exact, 2048)
def phase1_dist() -> array:
    def build():
        return _bfs([_SOLVED_EO], move_eo, eo_index, 2048, PHASE1_MOVES)
    return _load_or_build("phase1_eo", build)


# Phase 2: combined (CO, slice) distance (exact, 2187*495)
def phase2_dist() -> array:
    def build():
        size = 2187 * 495
        dist = array("B", [255] * size)
        start = (_SOLVED_CO, _SOLVED_EP)

        def idx(state):
            co, ep = state
            return co_index(co) * 495 + slice_index(ep)

        dist[idx(start)] = 0
        q = deque([start])
        while q:
            co, ep = q.popleft()
            d = dist[co_index(co) * 495 + slice_index(ep)]
            for mv in PHASE2_MOVES:
                nco = move_co(co, mv)
                nep = move_ep(ep, mv)
                ni = co_index(nco) * 495 + slice_index(nep)
                if dist[ni] == 255:
                    dist[ni] = d + 1
                    q.append((nco, nep))
        return dist
    return _load_or_build("phase2_co_slice", build)


# Phase 3: corner distance to G3 corners (40320) and edge distance (967680)
def phase3_corner_dist() -> array:
    def build():
        corners, _ = _g3_sets()
        return _bfs(list(corners), move_cp, corner_index, 40320, PHASE3_MOVES)
    return _load_or_build("phase3_corner", build)


def phase3_edge_dist() -> array:
    def build():
        _, edges = _g3_sets()
        return _bfs(list(edges), move_ep, edge_arr_index, 40320 * 24, PHASE3_MOVES)
    return _load_or_build("phase3_edge", build)


# Phase 4: full G3 solve.  Index G3 states by (corner96, edge6912).
def phase4_tables():
    """Return (dist array, corner96 map, edge6912 map, move transition helper)."""
    def build():
        corners, edges = _g3_sets()
        corner_ids = {cp: i for i, cp in enumerate(sorted(corners))}
        edge_ids = {ep: i for i, ep in enumerate(sorted(edges))}
        nc, ne = len(corner_ids), len(edge_ids)
        # transition tables in id space
        cmove = [[0] * len(PHASE4_MOVES) for _ in range(nc)]
        emove = [[0] * len(PHASE4_MOVES) for _ in range(ne)]
        for cp, cid in corner_ids.items():
            for mi, mv in enumerate(PHASE4_MOVES):
                cmove[cid][mi] = corner_ids[move_cp(cp, mv)]
        for ep, eid in edge_ids.items():
            for mi, mv in enumerate(PHASE4_MOVES):
                emove[eid][mi] = edge_ids[move_ep(ep, mv)]
        size = nc * ne
        dist = array("B", [255] * size)
        start = corner_ids[_SOLVED_CP] * ne + edge_ids[_SOLVED_EP]
        dist[start] = 0
        q = deque([start])
        while q:
            s = q.popleft()
            ci, ei = divmod(s, ne)
            d = dist[s]
            for mi in range(len(PHASE4_MOVES)):
                ns = cmove[ci][mi] * ne + emove[ei][mi]
                if dist[ns] == 255:
                    dist[ns] = d + 1
                    q.append(ns)
        return {
            "dist": dist,
            "corner_ids": corner_ids,
            "edge_ids": edge_ids,
            "cmove": cmove,
            "emove": emove,
            "ne": ne,
        }
    return _load_or_build("phase4_g3", build)


def build_all(verbose: bool = True) -> None:
    """Force-build every table (useful for a one-time warm-up)."""
    import time
    for name, fn in [
        ("phase1", phase1_dist),
        ("phase2", phase2_dist),
        ("phase3_corner", phase3_corner_dist),
        ("phase3_edge", phase3_edge_dist),
        ("phase4", phase4_tables),
    ]:
        t = time.time()
        fn()
        if verbose:
            print(f"built {name} in {time.time() - t:.1f}s")
