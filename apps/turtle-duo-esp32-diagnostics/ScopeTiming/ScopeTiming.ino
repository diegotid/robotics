// Quillo Turtle Duo: isolated oscilloscope training fixture only.
// Never run with sensors, drivers, actuators, or safety hardware attached.
// GPIO assignments are temporary, NOT the production pin map.
#include <Arduino.h>

constexpr uint8_t kReferencePin = 4;
constexpr uint8_t kDelayedPin = 5;
constexpr unsigned int kDelayUs = 2000;
constexpr unsigned int kRemainderUs = 3000;

void setup() {
  digitalWrite(kReferencePin, LOW);
  digitalWrite(kDelayedPin, LOW);
  pinMode(kReferencePin, OUTPUT);
  pinMode(kDelayedPin, OUTPUT);

  // One boot report over the board's USB-UART; never wait for a host.
  // Runtime memory sizes help check the selected board configuration.
  Serial.begin(115200);
  Serial.println("Quillo ScopeTiming: isolated diagnostic only");
  Serial.printf("Flash: %u bytes; PSRAM: %u bytes\n",
                static_cast<unsigned int>(ESP.getFlashChipSize()),
                static_cast<unsigned int>(ESP.getPsramSize()));
  Serial.println("GPIO4 reference; GPIO5 nominal +2000 us; no safety watchdog");
}

void loop() {
  // Nominal 100 Hz, 50% duty, and 2 ms separation between matching edges.
  // Software delays and GPIO overhead are intentionally observable, not
  // guaranteed real-time or a safety/watchdog implementation.
  digitalWrite(kReferencePin, HIGH);
  delayMicroseconds(kDelayUs);
  digitalWrite(kDelayedPin, HIGH);
  delayMicroseconds(kRemainderUs);
  digitalWrite(kReferencePin, LOW);
  delayMicroseconds(kDelayUs);
  digitalWrite(kDelayedPin, LOW);
  delay(kRemainderUs / 1000);  // Yield to FreeRTOS; period is approximate.
}
