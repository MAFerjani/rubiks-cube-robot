#include "StepController.h"

#include "cube_config.h"

void StepController::begin() {
  for (int i = 0; i < NUM_MOTORS; ++i) {
    pinMode(DIR_PIN[i], OUTPUT);
    pinMode(STEP_PIN[i], OUTPUT);
    digitalWrite(STEP_PIN[i], LOW);
    digitalWrite(DIR_PIN[i], LOW);
  }
#if ENABLE_PIN >= 0
  pinMode(ENABLE_PIN, OUTPUT);
  digitalWrite(ENABLE_PIN, LOW);  // active-low: LOW = drivers enabled
#endif
}

static int faceIndexOf(char c) {
  for (int i = 0; i < NUM_MOTORS; ++i) {
    if (FACE_LETTER[i] == c) return i;
  }
  return FACE_NONE;
}

Move StepController::parseMove(const String &token) {
  Move mv{FACE_NONE, 1, false};
  if (token.length() < 1) return mv;
  mv.face = faceIndexOf(token[0]);
  if (mv.face == FACE_NONE) return mv;
  if (token.length() == 1) {
    mv.quarters = 1;
    mv.ccw = false;
  } else if (token[1] == '2') {
    mv.quarters = 2;
    mv.ccw = false;
  } else if (token[1] == '\'') {
    mv.quarters = 1;
    mv.ccw = true;
  } else {
    mv.face = FACE_NONE;  // malformed
  }
  return mv;
}

// Trapezoidal single-motor stepping.  `level` is the DIR pin state.
void StepController::stepMotor(int motor, long steps, bool level) {
  const int dpin = DIR_PIN[motor];
  const int spin = STEP_PIN[motor];
  digitalWrite(dpin, level ? HIGH : LOW);
  delayMicroseconds(3);  // DIR setup time

  for (long s = 0; s < steps; ++s) {
    // Ramp: slow at the ends, fast in the middle.
    long fromEnd = min(s, steps - 1 - s);
    unsigned int delayUs = STEP_MIN_DELAY_US;
    if (fromEnd < ACCEL_STEPS) {
      // linear interpolation from START (slow) to MIN (fast)
      long span = STEP_START_DELAY_US - STEP_MIN_DELAY_US;
      delayUs = STEP_START_DELAY_US - (span * fromEnd) / ACCEL_STEPS;
    }
    digitalWrite(spin, HIGH);
    delayMicroseconds(STEP_PULSE_US);
    digitalWrite(spin, LOW);
    delayMicroseconds(delayUs);
  }
}

bool StepController::run(const Move &mv) {
  if (mv.face < 0 || mv.face >= NUM_MOTORS) return false;

  // Direction: clockwise base level, flipped by ccw and per-face calibration.
  bool cwLevel = (DIR_LEVEL_CW == HIGH);
  bool level = mv.ccw ? !cwLevel : cwLevel;
  if (DIR_SIGN[mv.face] < 0) level = !level;

  long steps = (long)STEPS_PER_90 * mv.quarters;

#if OVERSHOOT_STEPS > 0
  stepMotor(mv.face, steps + OVERSHOOT_STEPS, level);
  stepMotor(mv.face, OVERSHOOT_STEPS, !level);
#else
  stepMotor(mv.face, steps, level);
#endif
  return true;
}

bool StepController::run(const String &token) {
  Move mv = parseMove(token);
  return run(mv);
}

void StepController::jog(int faceIndex) {
  if (faceIndex < 0 || faceIndex >= NUM_MOTORS) return;
  Move cw{faceIndex, 1, false};
  run(cw);
  delay(400);
  Move ccw{faceIndex, 1, true};
  run(ccw);
}

void StepController::stop() {
#if ENABLE_PIN >= 0
  digitalWrite(ENABLE_PIN, HIGH);  // disable drivers
#endif
}
