// StepController -- drives the five DRV8825 stepper faces of the cube robot.
//
// A "move" is one face turn: a face letter (D,F,R,B,L) plus a quarter-turn count
// (1, 2 or 3) and a direction.  The solver emits R (cw 90), R2 (180), R' (ccw 90).

#pragma once

#include <Arduino.h>

struct Move {
  int face;        // FaceIndex, or FACE_NONE if unparseable
  int quarters;    // 1, 2, or 3
  bool ccw;        // true = counter-clockwise (looking at the face)
};

class StepController {
 public:
  void begin();

  // Parse a token like "R", "R2", "R'". Returns face==FACE_NONE on error.
  static Move parseMove(const String &token);

  // Execute one parsed move (blocking).  Returns false if the move is invalid.
  bool run(const Move &mv);

  // Convenience: parse + run.  Returns false on a bad token.
  bool run(const String &token);

  // Jog one face a single clockwise quarter and back, for calibration.
  void jog(int faceIndex);

  // Disable all drivers (emergency stop) if an ENABLE pin is wired.
  void stop();

 private:
  void stepMotor(int motor, long steps, bool level);
};
