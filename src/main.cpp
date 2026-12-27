#include <Arduino.h>
#include <Wire.h>
#include "SparkFun_Qwiic_Scale_NAU7802_Arduino_Library.h"

// ================== Settings ==================
#define SIMULATE 1                 // 1 = potentiometer on A0, 0 = real NAU7802
const uint32_t PERIOD_US = 3125;   // simulate mode only: 1 / 320 Hz

// ================== Globals ===================
NAU7802 scale;
bool streaming = false;
uint32_t nextSample = 0;           // simulate mode: when the next sample is due

// Send one data line: "time_us,raw"
void sendSample(uint32_t t, int32_t raw) {
  Serial.print(t);
  Serial.print(',');
  Serial.println(raw);
}

void setup() {
  Serial.begin(115200);

#if SIMULATE
  Serial.println("#SIMULATE mode (pot on A0)");
#else
  Wire.begin();
  Wire.setClock(400000);           // fast I2C
  if (!scale.begin()) {
    Serial.println("#ERR NAU7802 not found");
    while (1);                     // stop here; check wiring
  }
  scale.setGain(NAU7802_GAIN_128);
  scale.setSampleRate(NAU7802_SPS_320);
  scale.calibrateAFE();            // redo internal offset after settings change
#endif

  Serial.println("#READY");
}

void loop() {
  // ---- One-letter commands from the laptop ----
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 's') {
      streaming = true;
      nextSample = micros();
      Serial.println("#START");
    }
    if (c == 'x') {
      streaming = false;
      Serial.println("#STOP");
    }
  }

  if (!streaming) return;

  // ---- Take a sample when one is due ----
#if SIMULATE
  // Fake sensor: read the pot every 3125 us, like the NAU7802 at 320 Hz
  if ((int32_t)(micros() - nextSample) >= 0) {
    nextSample += PERIOD_US;
    uint32_t t = micros();
    int32_t raw = analogRead(A0) * 100L;   // scale to look like ADC counts
    sendSample(t, raw);
  }
#else
  // Real sensor: the NAU7802 sets the pace; take each reading when ready
  if (scale.available()) {
    uint32_t t = micros();
    int32_t raw = scale.getReading();
    sendSample(t, raw);
  }
#endif
}