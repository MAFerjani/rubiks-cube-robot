# Rubik's Cube Solving Robot

A robot that solves a scrambled Rubik's cube using an ESP32 and **five** stepper motors, one fewer
than the cube has faces. You enter the colours, a Python program finds a solution, and the ESP32
turns the faces.

<p align="center">
  <img src="docs/images/robot.jpg" alt="The finished robot: a 3D-printed purple frame holding a Rubik's cube between five stepper motors" width="560">
</p>

Built for EE491 (Mini Project), Electrical and Electronic Engineering, University of Tripoli, 2026.
It covers mechanical design, electronics, firmware and software:

- **Mechanics:** frame, motor stands and couplers designed in Onshape and 3D printed in PLA
- **Electronics:** ESP32 and five DRV8825 drivers, soldered on veroboard
- **Firmware:** C++ (Arduino framework, PlatformIO), with speed ramping and a serial protocol
- **Software:** Python solver, input checking and command-line app, with a test suite

## Solving with only five faces

The top face has no motor, so the robot can never turn it. Standard solvers use all six faces and
can't be used directly. Turns of the other five faces can still reach every state of the cube, so
the solver only has to be restricted to those five.

The solver follows [Thistlethwaite's method](https://www.jaapsch.net/puzzles/thistle.htm): it takes
the cube through four stages, using lookup tables to see how far each stage is from its goal, and
never uses a top-face turn.

Checked on 2,000 random cubes:

| | |
|---|---|
| Cubes solved | 2,000 of 2,000 |
| Top-face turns used | 0 |
| Average solution | 32.8 moves |
| Longest solution | 40 moves |
| Typical solve time | about 5 ms on a laptop, once the tables are built |

## How it works

```
Python app  --USB serial-->  ESP32  -->  5 x DRV8825  -->  5 x stepper motor  -->  cube faces
```

1. The app reads the 54 sticker colours one face at a time and rejects impossible cubes.
2. It shows the cube as a coloured net for you to confirm, then solves it.
3. It sends one move at a time and waits for the ESP32 to acknowledge it.

The robot can also shuffle the cube itself, then solve it by reversing the shuffle.

## Hardware

| Circuit | CAD model | Printing |
|:---:|:---:|:---:|
| <img src="docs/images/circuit.jpg" alt="Soldered veroboard with an ESP32 and five stepper drivers" height="320"> | <img src="docs/images/cad.png" alt="CAD model of the frame, motors and cube" height="320"> | <img src="docs/images/printing.jpg" alt="A part being 3D printed" height="320"> |

The circuit started on a breadboard, which couldn't carry enough motor current and had unreliable
connections, so it was rebuilt on soldered veroboard.

**Main parts:** ESP32 DevKit, 5 x DRV8825 drivers with heatsinks, 5 x NEMA 17 stepper motors,
5 x 100 µF capacitors, 12 V power adapter, 3x3x3 speed cube, 3D-printed frame.

| Face | Colour | Driver | DIR pin | STEP pin |
|---|---|---|---|---|
| U (top) | Green | none | - | - |
| D (bottom) | Blue | DRV1 | 18 | 15 |
| F (front) | White | DRV2 | 23 | 22 |
| R (right) | Orange | DRV3 | 33 | 32 |
| B (back) | Yellow | DRV4 | 26 | 14 |
| L (left) | Red | DRV5 | 12 | 13 |

## Try the solver without a robot

Needs Python 3.

```bash
cd host
pip install -r requirements.txt
python3 -m rubik.app shuffle --n 25 --offline   # simulate a shuffle and print the solution
python3 -m rubik.app solve --offline            # enter your own cube and print the moves
```

The first `solve` builds the lookup tables, which takes a minute or two. They are saved for later
runs.

## Run it on the robot

```bash
pio run -t upload                                       # flash the ESP32
cd host
python3 -m rubik.app solve --port /dev/ttyUSB0          # solve a cube you enter
python3 -m rubik.app shuffle --n 25 --port /dev/ttyUSB0 # shuffle, then solve
```

Calibrate first in `include/cube_config.h`: `STEPS_PER_90` sets the steps for a quarter turn,
`DIR_SIGN` flips a motor that turns the wrong way, and `OVERSHOOT_STEPS` helps if a layer sticks.
Send `CALIB ALL` from the serial monitor to move each motor a quarter turn and back.

### Serial protocol

Text lines at 115200 baud. Moves use the face letters `D F R B L`, followed by nothing (clockwise),
`2` (half turn) or `'` (anticlockwise).

| Computer sends | ESP32 replies |
|---|---|
| `PING` | `READY` |
| `M R2` | `ACK R2` |
| `SHUFFLE 25` | `SEQ R2 D' ...`, then `DONE` |
| `CALIB ALL` | `ACK` |
| `STOP` | `STOPPED` |

## Tests

```bash
cd host
pytest
```

The tests check the cube model, input validation and shuffles, and confirm that solutions solve the
cube without ever turning the top face.

## Project layout

```
host/rubik/            Python app, cube model, input checking and serial link
host/rubik/solver/     five-face solver
host/tests/            tests
src/main.cpp           ESP32 firmware
lib/StepController/    stepper motor control
include/cube_config.h  pins, speeds and calibration
```

## Possible improvements

- Read the colours with a camera instead of typing them in
- Use microstepping and tuned acceleration for faster, quieter turns
- Add sensors to detect a layer that hasn't lined up
