// ESP32 Rubik's cube robot firmware.
//
// Speaks the line protocol in host/rubik/serial_link.py: the host streams one
// move at a time and waits for an ACK.  Modes: EXEC (M), SHUFFLE, CALIB, STOP.
//
//   Host -> ESP                 ESP -> Host
//   PING                        READY
//   M <move>                    ACK <move>
//   SHUFFLE <n>                 SEQ <m1> <m2> ...   then DONE
//   CALIB <face|ALL>            ACK
//   STOP                        STOPPED

#include <Arduino.h>

#include "StepController.h"
#include "cube_config.h"

static StepController motors;
static const char DRIVEN_FACES[] = {'D', 'F', 'R', 'B', 'L'};

static String readLine() {
  String line;
  while (true) {
    while (Serial.available()) {
      char c = (char)Serial.read();
      if (c == '\n') return line;
      if (c != '\r') line += c;
    }
    delay(1);
  }
}

// Build a random move token (face + suffix), avoiding the previous face.
static String randomMove(char avoidFace) {
  char face;
  do {
    face = DRIVEN_FACES[esp_random() % 5];
  } while (face == avoidFace);
  const char *suffixes[] = {"", "2", "'"};
  return String(face) + suffixes[esp_random() % 3];
}

static void handleShuffle(int n) {
  const int MAX_SHUFFLE = 60;
  if (n <= 0) n = DEFAULT_SHUFFLE_MOVES;
  if (n > MAX_SHUFFLE) n = MAX_SHUFFLE;
  String seq = "SEQ";
  char last = 0;
  String moves[MAX_SHUFFLE];
  for (int i = 0; i < n; ++i) {
    String mv = randomMove(last);
    last = mv[0];
    moves[i] = mv;
    seq += " " + mv;
  }
  // Report the sequence first so the host can track state even if a move fails.
  Serial.println(seq);
  for (int i = 0; i < n; ++i) {
    motors.run(moves[i]);
  }
  Serial.println("DONE");
}

static void handleCalib(const String &arg) {
  if (arg == "ALL" || arg.length() == 0) {
    for (int i = 0; i < NUM_MOTORS; ++i) {
      Serial.print("# jogging face ");
      Serial.println(FACE_LETTER[i]);
      motors.jog(i);
      delay(300);
    }
  } else {
    for (int i = 0; i < NUM_MOTORS; ++i) {
      if (FACE_LETTER[i] == arg[0]) motors.jog(i);
    }
  }
  Serial.println("ACK");
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  motors.begin();
  delay(200);
  Serial.println("READY");
}

void loop() {
  String line = readLine();
  line.trim();
  if (line.length() == 0) return;

  if (line == "PING") {
    Serial.println("READY");
  } else if (line.startsWith("M ")) {
    String token = line.substring(2);
    token.trim();
    Move mv = StepController::parseMove(token);
    if (mv.face == FACE_NONE) {
      Serial.println("ERR bad move " + token);
    } else {
      motors.run(mv);
      Serial.println("ACK " + token);
    }
  } else if (line.startsWith("SHUFFLE")) {
    int n = DEFAULT_SHUFFLE_MOVES;
    int sp = line.indexOf(' ');
    if (sp > 0) n = line.substring(sp + 1).toInt();
    handleShuffle(n);
  } else if (line.startsWith("CALIB")) {
    String arg = "";
    int sp = line.indexOf(' ');
    if (sp > 0) {
      arg = line.substring(sp + 1);
      arg.trim();
    }
    handleCalib(arg);
  } else if (line == "STOP") {
    motors.stop();
    Serial.println("STOPPED");
  } else {
    Serial.println("ERR unknown " + line);
  }
}
