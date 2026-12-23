"""Restricted Rubik's cube solvers (never turn the frozen U/green face).

Public entry point:

    from rubik.solver import solve
    moves = solve(cube)               # list of moves using only D,F,R,B,L

``solve`` uses the Thistlethwaite phased solver.  For the self-shuffle flow the
caller already knows the scramble, so ``solve_reverse`` is optimal and needs no
tables.
"""

from .thistlethwaite import solve
from .reverse import solve_reverse

__all__ = ["solve", "solve_reverse"]
