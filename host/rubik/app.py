"""Command-line app: enter a cube state or self-shuffle, confirm, solve, stream.

Examples::

    # Solve a cube you type in (colour letters, 54 chars):
    python -m rubik.app solve --port /dev/cu.usbserial-0001

    # Solve without a robot connected (just print the moves):
    python -m rubik.app solve --offline

    # Self-shuffle on the robot, then solve it:
    python -m rubik.app shuffle --n 25 --port /dev/cu.usbserial-0001

    # Simulate a shuffle in software and print the solution:
    python -m rubik.app shuffle --n 25 --offline
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .cube import CubieCube, solved_cube
from .facelet import (
    FACE_TO_COLOR,
    FaceletError,
    color_order_to_faces,
    normalize,
    validate,
)
from . import net
from .scramble import random_scramble
from .solver import solve, solve_reverse

# The colour order the user enters faces in (top, front, right, back, left, bottom).
DEFAULT_COLOR_ORDER = "GWRYOB"

_COLOR_NAME = {"G": "Green", "W": "White", "R": "Red",
               "Y": "Yellow", "O": "Orange", "B": "Blue"}
_FACE_POSITION = {"U": "top", "R": "right", "F": "front",
                  "D": "bottom", "L": "left", "B": "back"}
_COLOR_TO_FACE = {"G": "U", "W": "F", "R": "L", "Y": "B", "O": "R", "B": "D"}


def _order_description(color_order: str) -> str:
    parts = []
    for c in color_order:
        parts.append(f"{_COLOR_NAME[c]} ({_FACE_POSITION[_COLOR_TO_FACE[c]]})")
    return ", then ".join(parts)


# For each canonical face, which neighbouring face sits at each edge of its 3x3
# grid when read in the model's convention.  Used to orient the user's cube.
_ADJ = {
    "U": {"top": "B", "bottom": "F", "left": "L", "right": "R"},
    "R": {"top": "U", "bottom": "D", "left": "F", "right": "B"},
    "F": {"top": "U", "bottom": "D", "left": "L", "right": "R"},
    "D": {"top": "F", "bottom": "B", "left": "L", "right": "R"},
    "L": {"top": "U", "bottom": "D", "left": "B", "right": "F"},
    "B": {"top": "U", "bottom": "D", "left": "R", "right": "L"},
}

_VALID_COLORS = set(_COLOR_NAME)


def _face_frame(face: str) -> str:
    """A little diagram telling the user how to orient one face for reading."""
    color = FACE_TO_COLOR[face]
    adj = _ADJ[face]
    t, b = _COLOR_NAME[FACE_TO_COLOR[adj["top"]]], _COLOR_NAME[FACE_TO_COLOR[adj["bottom"]]]
    l, r = _COLOR_NAME[FACE_TO_COLOR[adj["left"]]], _COLOR_NAME[FACE_TO_COLOR[adj["right"]]]
    center = _COLOR_NAME[color]
    return (
        f"        top -> {t} side\n"
        f"   left -> {l:<6}  [ {center} centre ]  {r} side <- right\n"
        f"        bottom -> {b} side"
    )


def _prompt_face(index: int, total: int, face: str) -> str:
    """Read the 9 stickers of one face, checking length, colours and centre."""
    color = FACE_TO_COLOR[face]
    print(f"\nFace {index}/{total}: the {_COLOR_NAME[color].upper()} "
          f"({_FACE_POSITION[face]}) face.")
    print("Turn the cube so this face points at you, oriented like this:")
    print(_face_frame(face))
    while True:
        raw = input("  9 stickers (top row, middle, bottom): ")
        s = normalize(raw)
        if len(s) != 9:
            print(f"    ! need exactly 9 letters, got {len(s)}.")
            continue
        bad = [ch for ch in s if ch not in _VALID_COLORS]
        if bad:
            print(f"    ! not a colour: {' '.join(sorted(set(bad)))}. Use G W R Y O B.")
            continue
        if s[4] != color:
            print(f"    ! the centre (5th sticker) is {_COLOR_NAME[s[4]]}, but this is "
                  f"the {_COLOR_NAME[color]} face. Re-check the orientation.")
            continue
        return s


def _read_state_guided(color_order: str) -> CubieCube:
    print("\nGuided entry: I'll take one face at a time and check it as we go.")
    print("Keep the cube in a fixed orientation and just turn it to face each side.\n")
    faces_in_order = [_COLOR_TO_FACE[c] for c in color_order]
    while True:
        blocks = {}
        for i, face in enumerate(faces_in_order, 1):
            blocks[face] = _prompt_face(i, len(faces_in_order), face)
        canonical = "".join(blocks[f] for f in "URFDLB")
        try:
            _, cube = validate(canonical)
            return cube
        except FaceletError as exc:
            print(f"\n  ! The finished cube isn't valid: {exc}")
            print("  This means some stickers are in impossible spots. Let's redo it.")
            if input("  Re-enter all faces? [Y/n] ").strip().lower() in ("n", "no"):
                raise SystemExit(1)


def _confirm_state(cube: CubieCube, assume_yes: bool = False) -> bool:
    print("\nHere is the cube you entered:\n")
    net.print_net(cube.to_facelets())
    if cube.is_solved():
        print("\nThis cube is already solved.")
        return True
    if assume_yes:
        return True
    ans = input("\nIs this correct? [y/N] ").strip().lower()
    return ans in ("y", "yes")


def _print_solution(moves: List[str]) -> None:
    if not moves:
        print("Already solved - no moves needed.")
        return
    print(f"\nSolution ({len(moves)} moves, never turns the green top face):")
    print("  " + " ".join(moves))


def _stream(moves: List[str], port: str, baud: int) -> None:
    from .serial_link import CubeRobot

    def progress(i, total, mv):
        print(f"\r  executing {i}/{total}: {mv:<3}", end="", flush=True)

    with CubeRobot(port, baud) as robot:
        robot.run(moves, progress=progress)
    print("\nDone. The cube should be solved.")


def _read_state_interactive(face_order: str, color_order: str) -> CubieCube:
    print(
        "Enter the 54 sticker colours, one face at a time in this order:\n"
        f"  {_order_description(color_order)}.\n"
        "Read each face left-to-right, top-to-bottom. Colours: G W R Y O B.\n"
        "(Spaces between faces are fine.)\n"
    )
    while True:
        try:
            raw = input("state> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            raise SystemExit(1)
        try:
            _, cube = validate(raw, order=face_order)
            return cube
        except FaceletError as exc:
            print(f"  ! {exc}\n  Please try again.")


def cmd_solve(args: argparse.Namespace) -> int:
    try:
        face_order = color_order_to_faces(args.order)
    except FaceletError as exc:
        print(f"Bad --order: {exc}", file=sys.stderr)
        return 2

    if args.state:
        try:
            _, cube = validate(args.state, order=face_order)
        except FaceletError as exc:
            print(f"Invalid state: {exc}", file=sys.stderr)
            return 2
    elif args.raw:
        cube = _read_state_interactive(face_order, args.order.upper())
    else:
        cube = _read_state_guided(args.order.upper())

    if not _confirm_state(cube, args.yes):
        print("Cancelled. Re-enter the state and try again.")
        return 1

    moves = solve(cube)
    _print_solution(moves)

    if not args.offline and moves:
        _stream(moves, args.port, args.baud)
    return 0


def cmd_shuffle(args: argparse.Namespace) -> int:
    if args.offline:
        # Simulate the scramble in software.
        scramble = random_scramble(args.n, seed=args.seed)
        cube = solved_cube().apply_sequence(scramble)
        print(f"Simulated scramble ({args.n} moves): {' '.join(scramble)}")
    else:
        from .serial_link import CubeRobot

        with CubeRobot(args.port, args.baud) as robot:
            print(f"Asking the robot to shuffle {args.n} moves...")
            scramble = robot.shuffle(args.n)
        cube = solved_cube().apply_sequence(scramble)
        print(f"Robot scramble: {' '.join(scramble)}")

    _confirm_state(cube, assume_yes=True)

    # The scramble is known, so the reverse is an optimal U-free solution.
    moves = solve_reverse(scramble)
    _print_solution(moves)

    if not args.offline:
        _stream(moves, args.port, args.baud)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--port", default="/dev/cu.usbserial-0001", help="serial port")
    common.add_argument("--baud", type=int, default=115200)
    common.add_argument("--offline", action="store_true",
                        help="do not connect to the robot; just print moves")

    ps = sub.add_parser("solve", parents=[common], help="solve a given cube state")
    ps.add_argument("--state", help="54-char colour string (else prompt)")
    ps.add_argument("--order", default=DEFAULT_COLOR_ORDER,
                    help=f"face entry order by colour (default {DEFAULT_COLOR_ORDER}: "
                         "Green, White, Red, Yellow, Orange, Blue)")
    ps.add_argument("--raw", action="store_true",
                    help="type all 54 stickers at once instead of guided per-face entry")
    ps.add_argument("-y", "--yes", action="store_true", help="skip confirmation")
    ps.set_defaults(func=cmd_solve)

    ph = sub.add_parser("shuffle", parents=[common], help="scramble then solve")
    ph.add_argument("--n", type=int, default=25, help="number of scramble moves")
    ph.add_argument("--seed", type=int, default=None)
    ph.set_defaults(func=cmd_shuffle)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
