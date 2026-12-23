"""Trivial optimal solve for the self-shuffle flow.

When the robot scrambled itself we already know the exact move sequence, so the
solution is simply its inverse -- guaranteed valid, U-free, and no search.
"""

from __future__ import annotations

from typing import List, Sequence

from ..cube import invert_sequence


def solve_reverse(scramble: Sequence[str]) -> List[str]:
    """Return the moves that undo ``scramble``."""
    return invert_sequence(scramble)
