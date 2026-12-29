#include <Arduino.h>
#include <Wire.h>
#include "SparkFun_Qwiic_Scale_NAU7802_Arduino_Library.h"

#define SIMULATE 1                 // Simulate mode: 1 = potentiometer, 0 = NAU7802
const uint32_t PERIOD_US = 3125;   // 1 / 320 Hz

NAU7802 scale;
bool streaming = false;
uint32_t nextSample = 0;          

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
  Wire.setClock(400000);           
  if (!scale.begin()) {
    Serial.println("#ERR NAU7802 not found");
    while (1);                     
  }
  scale.setGain(NAU7802_GAIN_128);
  scale.setSampleRate(NAU7802_SPS_320);
  scale.calibrateAFE();            
#endif

  Serial.println("#READY");
}

void loop() {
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

#if SIMULATE
  if ((int32_t)(micros() - nextSample) >= 0) {
    nextSample += PERIOD_US;
    uint32_t t = micros();
    int32_t raw = analogRead(A0) * 100L;  
    sendSample(t, raw);
  }
#else
  if (scale.available()) {
    uint32_t t = micros();
    int32_t raw = scale.getReading();
    sendSample(t, raw);
  }
#endif
}