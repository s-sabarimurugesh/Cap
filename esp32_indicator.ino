/*
 * esp32_indicator.ino
 * CAP - Smart Hostel Attendance Management System
 * Polls the Flask backend's /api/state endpoint over Wi-Fi and drives
 * a green LED + buzzer (recognized), a red LED (unknown), or nothing (idle).
 *
 * Wiring (see Appendix E of the project report):
 *   GPIO25 -> Green LED (through ~220 ohm resistor)
 *   GPIO26 -> Red LED   (through ~220 ohm resistor)
 *   GPIO27 -> Active buzzer
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>   // install via Library Manager: "ArduinoJson"

const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Replace with the IP address (or hostname) of the machine running app.py
const char* STATE_URL = "http://192.168.1.100:5000/api/state";

const int GREEN_LED = 25;
const int RED_LED   = 26;
const int BUZZER    = 27;

const unsigned long POLL_INTERVAL_MS = 500;
unsigned long lastPoll = 0;

void setOutputs(const String& status) {
  if (status == "recognized") {
    digitalWrite(GREEN_LED, HIGH);
    digitalWrite(RED_LED, LOW);
    tone(BUZZER, 2000, 150); // one short beep
  } else if (status == "unknown") {
    digitalWrite(GREEN_LED, LOW);
    digitalWrite(RED_LED, HIGH);
    noTone(BUZZER);
  } else { // idle
    digitalWrite(GREEN_LED, LOW);
    digitalWrite(RED_LED, LOW);
    noTone(BUZZER);
  }
}

String httpGetState(const char* url) {
  HTTPClient http;
  http.begin(url);
  http.setTimeout(2000);
  int code = http.GET();
  String status = "idle";

  if (code == 200) {
    String payload = http.getString();
    StaticJsonDocument<256> doc;
    DeserializationError err = deserializeJson(doc, payload);
    if (!err) {
      status = doc["status"].as<String>();
    }
  } else {
    Serial.printf("HTTP GET failed, code=%d\n", code);
  }

  http.end();
  return status;
}

void connectWiFi() {
  Serial.printf("Connecting to Wi-Fi SSID: %s\n", WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.println("\nWi-Fi connected, IP: " + WiFi.localIP().toString());
}

void setup() {
  Serial.begin(115200);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);
  setOutputs("idle");
  connectWiFi();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  unsigned long now = millis();
  if (now - lastPoll >= POLL_INTERVAL_MS) {
    lastPoll = now;
    String status = httpGetState(STATE_URL);
    setOutputs(status);
  }
}
