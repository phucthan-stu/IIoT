#include <Arduino.h>

// Thu tu day: IN1, IN2, IN3, IN4. Khong doi day so voi ban thu dau.
const uint8_t PINS[4] = {3, 4, 5, 6};
const uint8_t PHASES[8][4] = {
  {1, 0, 0, 0}, {1, 1, 0, 0},
  {0, 1, 0, 0}, {0, 1, 1, 0},
  {0, 0, 1, 0}, {0, 0, 1, 1},
  {0, 0, 0, 1}, {1, 0, 0, 1}
};
const unsigned long STEP_INTERVAL_MS = 4;
const uint16_t STEPS_PER_COMMAND = 512;

int phaseIndex = 0;          // Hang kich cuon day, KHONG phai vi tri do duoc.
int direction = 1;
uint16_t remainingSteps = 0;
unsigned long lastStepAt = 0;
bool running = false;

void releaseMotor() {
  for (int i = 0; i < 4; i++) digitalWrite(PINS[i], LOW);
}

void stopMotor() {
  running = false;
  remainingSteps = 0;
  releaseMotor();           // Ngat kich truoc khi in log.
  Serial.println("STOP - coils OFF");
}

void startMove(int newDirection) {
  // f/r trong luc dang chay THAY THE lenh cu bang 512 buoc moi.
  // Chi thu cham, khong tai; chua co tang/giam toc.
  direction = newDirection;
  remainingSteps = STEPS_PER_COMMAND;
  lastStepAt = millis();
  running = true;
  Serial.println(direction == 1 ? "START forward" : "START reverse");
}

void handleSerial() {
  // Doc toi da mot ky tu moi luot de khong giu loop trong vong doc dai.
  if (Serial.available() <= 0) return;
  char command = Serial.read();
  if (command == 's') stopMotor();
  else if (command == 'f') startMove(1);
  else if (command == 'r') startMove(-1);
  // Bo qua newline, carriage return va cac ky tu khac.
}

void updateMotor() {
  if (!running) return;
  unsigned long now = millis();
  // Phep tru unsigned van dung khi millis quay vong.
  if (now - lastStepAt < STEP_INTERVAL_MS) return;

  // Moi luot chi phat mot buoc; khong phat don buoc de bu thoi gian tre.
  lastStepAt = now;
  phaseIndex = (phaseIndex + direction + 8) % 8;
  for (int i = 0; i < 4; i++) {
    digitalWrite(PINS[i], PHASES[phaseIndex][i]);
  }
  remainingSteps--;
  // Giu trang thai buoc cuoi du mot khoang thoi gian truoc khi nha cuon.
}

void setup() {
  for (int i = 0; i < 4; i++) pinMode(PINS[i], OUTPUT);
  releaseMotor();
  Serial.begin(115200);
  // Khong cho Serial ket noi: motor mac dinh dung.
}

void loop() {
  handleSerial();           // Xu ly lenh dung truoc khi xet phat buoc.
  if (running && remainingSteps == 0) {
    if (millis() - lastStepAt >= STEP_INTERVAL_MS) {
      running = false;
      releaseMotor();
      Serial.println("DONE - coils OFF");
    }
    return;
  }
  updateMotor();
}
