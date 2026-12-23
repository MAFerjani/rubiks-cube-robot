"""Serial link between the host and the ESP32 cube robot.

Line-based ASCII protocol at 115200 baud.  The host sends one move at a time and
waits for an ``ACK`` so the ESP32 paces itself and never overruns its motors.

    Host -> ESP                     ESP -> Host
    ------------------------------  ----------------------------------
    PING                            READY
    M <move>       (e.g. M R2)      ACK <move>
    SHUFFLE <n>                     SEQ <m1> <m2> ...   then  DONE
    CALIB <face|ALL>                ACK
    STOP                            STOPPED

Moves use the logical face letters the solver emits (D, F, R, B, L) with the
usual suffixes: "R" (cw 90), "R2" (180), "R'" (ccw 90).  ``pyserial`` is
imported lazily so the rest of the package works without it installed.
"""

from __future__ import annotations

import time
from typing import List, Optional, Sequence


class SerialError(RuntimeError):
    pass


class CubeRobot:
    """Talk to the ESP32 over a serial port."""

    def __init__(self, port: str, baud: int = 115200, timeout: float = 5.0):
        try:
            import serial  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise SerialError(
                "pyserial is not installed. Run: pip install pyserial"
            ) from exc
        self._serial = serial.Serial(port, baud, timeout=timeout)
        self.timeout = timeout
        time.sleep(2.0)  # allow the ESP32 to reset after opening the port
        self._drain()

    # -- low level ------------------------------------------------------------
    def _drain(self) -> None:
        self._serial.reset_input_buffer()

    def _send(self, line: str) -> None:
        self._serial.write((line.strip() + "\n").encode("ascii"))
        self._serial.flush()

    def _read_line(self) -> str:
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            raw = self._serial.readline()
            if raw:
                return raw.decode("ascii", "replace").strip()
        raise SerialError("timed out waiting for the robot")

    def _expect(self, prefix: str) -> str:
        while True:
            line = self._read_line()
            if line.startswith(("ERR", "#")):
                if line.startswith("ERR"):
                    raise SerialError(f"robot error: {line}")
                continue  # '#' lines are debug/log, ignore
            if line.startswith(prefix):
                return line
            raise SerialError(f"expected {prefix!r}, got {line!r}")

    # -- high level -----------------------------------------------------------
    def ping(self) -> None:
        self._send("PING")
        self._expect("READY")

    def send_move(self, move: str) -> None:
        self._send(f"M {move}")
        self._expect("ACK")

    def run(self, moves: Sequence[str], progress=None) -> None:
        """Stream a full solution, waiting for an ACK after each move."""
        total = len(moves)
        for i, mv in enumerate(moves, 1):
            self.send_move(mv)
            if progress:
                progress(i, total, mv)

    def shuffle(self, n: int) -> List[str]:
        """Ask the robot to physically scramble; return the moves it made."""
        self._send(f"SHUFFLE {n}")
        seq_line = self._expect("SEQ")
        self._expect("DONE")
        return seq_line.split()[1:]

    def calibrate(self, face: str = "ALL") -> None:
        self._send(f"CALIB {face}")
        self._expect("ACK")

    def stop(self) -> None:
        self._send("STOP")
        self._expect("STOPPED")

    def close(self) -> None:
        try:
            self._serial.close()
        except Exception:  # pragma: no cover
            pass

    def __enter__(self) -> "CubeRobot":
        self.ping()
        return self

    def __exit__(self, *exc) -> None:
        self.close()
