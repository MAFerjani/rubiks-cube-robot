// config.h -- hardware configuration for the ESP32 Rubik's cube robot.
//
// Five DRV8825 drivers turn five faces; the top (green, U) face has no motor.
// Logical faces use the URFDLB convention the host solver emits:
//   U = green (frozen, no motor)   D = blue    F = white
//   R = orange                     B = yellow  L = red
//
// The mapping below matches the wiring table in README.md.  Values
// marked "CALIBRATE" must be measured on the assembled machine (see CALIB mode).

#pragma once

// ---- Number of driven faces -------------------------------------------------
#define NUM_MOTORS 5

// ---- Face indexing ----------------------------------------------------------
// Order of the 5 driven faces.  Index into the pin/sign arrays below.
enum FaceIndex { FACE_D = 0, FACE_F, FACE_R, FACE_B, FACE_L, FACE_NONE = -1 };

// Logical face letters, one per motor index (must match FaceIndex order).
static const char FACE_LETTER[NUM_MOTORS] = {'D', 'F', 'R', 'B', 'L'};

// ---- Driver pins (DIR, STEP) per motor, in FaceIndex order ------------------
//   DRV1 D: DIR 18 STP 15   DRV2 F: DIR 23 STP 22   DRV3 R: DIR 33 STP 32
//   DRV4 B: DIR 26 STP 14   DRV5 L: DIR 12 STP 13
static const int DIR_PIN[NUM_MOTORS]  = {18, 23, 33, 26, 12};
static const int STEP_PIN[NUM_MOTORS] = {15, 22, 32, 14, 13};

// Optional shared driver-enable pin (active LOW on DRV8825). -1 = not wired.
#define ENABLE_PIN -1

// ---- Motion parameters ------------------------------------------------------
// Steps for a 90-degree face turn = motor_steps_per_rev * microstep / 4 * gear.
// 200-step (1.8 deg) motor, full-step, 1:1 gearing -> 50.  CALIBRATE.
#define STEPS_PER_90 50

// Per-face direction sign: +1 keeps "clockwise looking at the face" as the DIR
// level below; -1 flips it.  CALIBRATE each motor with CALIB mode.
static const int DIR_SIGN[NUM_MOTORS] = {+1, +1, +1, +1, +1};

// DIR pin level that produces a clockwise turn (before DIR_SIGN is applied).
#define DIR_LEVEL_CW HIGH

// Step pulse width and speed.  A trapezoidal ramp runs between MIN and MAX.
#define STEP_PULSE_US   3     // HIGH time of each STEP pulse (min ~1.9us)
#define STEP_MIN_DELAY_US 8000 // fastest inter-step delay (top speed)
#define STEP_START_DELAY_US 12000 // slowest inter-step delay (ramp start/end)
#define ACCEL_STEPS     20    // steps spent ramping up (and down)

// Extra "seat the layer" motion: over-rotate then come back, in steps.
// 0 disables.  CALIBRATE if the cube binds.
#define OVERSHOOT_STEPS 0

// ---- Self-shuffle -----------------------------------------------------------
#define DEFAULT_SHUFFLE_MOVES 25

// ---- Serial -----------------------------------------------------------------
#define SERIAL_BAUD 115200
