"""Render a cube state as an unfolded 2D net for terminal confirmation.

    ::

                U U U
                U U U
                U U U
        L L L   F F F   R R R   B B B
        ... (middle band) ...
                D D D
                D D D
                D D D

Faces are coloured with ANSI backgrounds matching the physical stickers, with
the colour letter printed on top so it also reads on a mono terminal.
"""

from __future__ import annotations

from .cube import FACE_NAMES
from .facelet import FACE_TO_COLOR, to_face_string

# Face-only letters that never appear as colour letters; their presence marks a
# string as already being in face-letter form.
_FACE_ONLY = set("UFDL")


def _as_faces(state: str) -> str:
    """Accept either a colour-letter or a face-letter string, return faces."""
    s = "".join(state.split()).upper()
    if any(ch in _FACE_ONLY for ch in s):
        return s  # already face letters
    return to_face_string(s)

# face letter -> (ANSI 256 background code, readable foreground code)
_FACE_STYLE = {
    "U": (46, 16),    # green  bg, black fg
    "R": (208, 16),   # orange
    "F": (231, 16),   # white
    "D": (21, 231),   # blue   bg, white fg
    "L": (196, 16),   # red
    "B": (226, 16),   # yellow
}

_FACE_START = {name: i * 9 for i, name in enumerate(FACE_NAMES)}


def _cell(face_letter: str, use_color: bool) -> str:
    color_letter = FACE_TO_COLOR[face_letter]
    if not use_color:
        return f" {color_letter} "
    bg, fg = _FACE_STYLE[face_letter]
    return f"\x1b[48;5;{bg}m\x1b[38;5;{fg}m {color_letter} \x1b[0m"


def _face_row(face_string: str, face: str, row: int, use_color: bool) -> str:
    start = _FACE_START[face] + row * 3
    return "".join(_cell(face_string[start + c], use_color) for c in range(3))


def render(state: str, use_color: bool = True) -> str:
    """Return a printable net for ``state`` (colour- or face-letter string)."""
    fs = _as_faces(state)
    pad = "         "  # width of one face (3 cells * 3 chars)
    lines = []
    for r in range(3):
        lines.append(pad + _face_row(fs, "U", r, use_color))
    for r in range(3):
        lines.append(
            "".join(_face_row(fs, f, r, use_color) for f in ("L", "F", "R", "B"))
        )
    for r in range(3):
        lines.append(pad + _face_row(fs, "D", r, use_color))
    return "\n".join(lines)


def print_net(state: str, use_color: bool = True) -> None:
    print(render(state, use_color))
