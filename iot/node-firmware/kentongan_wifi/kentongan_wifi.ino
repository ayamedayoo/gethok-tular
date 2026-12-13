// SPDX-License-Identifier: MIT
// Kentongan Mesh - firmware CADANGAN (ESP32 + WiFi + MQTT), dipakai bila papan LoRa belum tersedia.
// Jalur utama tetap Meshtastic (lihat ../meshtastic/). Kontrak topik: PRD Bagian 12.
//
// Perangkat: ESP32 DevKit, OLED SSD1306 128x64 (I2C), buzzer aktif, relay 1 kanal (pengeras suara),
//            tombol UMUMKAN, tombol LAPOR (tekan 1x/2x/3x = aman / butuh jemput / jalan putus).
// Pustaka (Library Manager): PubSubClient (MIT), Adafruit SSD1306 (BSD), Adafruit GFX (BSD), ArduinoJson (MIT).
//
// Aturan keselamatan: pesan masuk HANYA ditampilkan + bunyi pendek. Relay pengeras suara aktif bila
// perangkat desa menekan UMUMKAN, atau bila operator mengirim perintah bunyi (dikonfirmasi di dashboard).

#include <atomic>
#include <esp_random.h>
#include <esp_timer.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "secrets.h"   // salin dari secrets.example.h; JANGAN di-commit

#define PIN_BUZZER   25
#define PIN_RELAY    26
#define PIN_BTN_ANN  32   // UMUMKAN
#define PIN_BTN_REP  33   // LAPOR
#define RELAY_MS     20000UL
#define TELEMETRY_MS 300000UL

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
WiFiClientSecure net;
PubSubClient mqtt(net);

String lastText = "Menunggu kabar...";
String lastAlertId = "";
bool lastAlertSimulated = true;
esp_timer_handle_t relayTimer = nullptr;
std::atomic<bool> relayActive{false};
unsigned long lastTelemetry = 0;
int repPresses = 0; unsigned long repFirst = 0;

String topic(const char* dir, const char* kind) {
  return String("gt/v1/") + REGION_ID + "/" + dir + "/" + kind;
}

void show(const String& s) {
  oled.clearDisplay(); oled.setTextSize(1); oled.setTextColor(SSD1306_WHITE); oled.setCursor(0, 0);
  oled.print(s); oled.display();
}

void beepShort() {               // pola pendek: tiga ketukan
  for (int i = 0; i < 3; i++) { digitalWrite(PIN_BUZZER, HIGH); delay(120); digitalWrite(PIN_BUZZER, LOW); delay(120); }
}

void relayOff(void*) {
  digitalWrite(PIN_RELAY, LOW);
  relayActive.store(false);
}

void relayOn() {
  if (!relayTimer || relayActive.exchange(true)) return;
  digitalWrite(PIN_RELAY, HIGH);
  // Penghentian pulsa tidak menunggu loop WiFi/MQTT atau tombol dilepas.
  if (esp_timer_start_once(relayTimer, RELAY_MS * 1000ULL) != ESP_OK) relayOff(nullptr);
}

bool publish(const char* kind, JsonDocument& doc) {
  doc["node_id"] = NODE_ID;
  char buf[256]; size_t n = serializeJson(doc, buf);
  const String nodeTopic = topic("up", kind) + "/" + NODE_ID;
  return mqtt.publish(nodeTopic.c_str(), (const uint8_t*)buf, n, false);
}

void onMessage(char* t, byte* payload, unsigned int len) {
  JsonDocument doc;
  if (deserializeJson(doc, payload, len)) return;
  String tp(t);
  if (tp == topic("down", "alert")) {
    String txt = doc["mesh_text"] | "";
    if (txt.indexOf("bukan kanal resmi") < 0) return;     // tolak pesan tanpa atribusi
    lastText = txt; lastAlertId = doc["alert_id"] | "";
    lastAlertSimulated = (doc["simulated"] | true) || txt.startsWith("[SIMULASI]");
    show(lastText); beepShort();
    JsonDocument ack; ack["alert_id"] = lastAlertId; publish("ack", ack);
  } else if (tp == topic("down", "sound")) {
    JsonVariantConst destination = doc["node_id"];
    const bool addressedHere = destination.is<JsonVariantConst>() &&
        (destination.isNull() || destination == NODE_ID);
    const char* alertId = doc["alert_id"] | "";
    const char* pattern = doc["pattern"] | "";
    if (!lastAlertSimulated && !(doc["simulated"] | true) && lastAlertId.length()
        && lastAlertId == alertId && strcmp(pattern, "umumkan") == 0
        && addressedHere) relayOn();
  }
}

void sendReport(int code) {
  JsonDocument d; d["code"] = code; d["people"] = nullptr;
  char messageId[38];
  snprintf(messageId, sizeof(messageId), "wifi:%08lx%08lx%08lx%08lx",
           (unsigned long)esp_random(), (unsigned long)esp_random(),
           (unsigned long)esp_random(), (unsigned long)esp_random());
  d["message_id"] = messageId;
  d["raw"] = String("GTR|") + NODE_ID + "|" + code + "|";
#ifdef NODE_LAT
  d["lat"] = NODE_LAT; d["lng"] = NODE_LNG;
#endif
  const bool sent = publish("report", d);
  const char* lbl[] = {"", "Aman", "Butuh jemput", "Jalan putus"};
  show(String(sent ? "Laporan dikirim:\n" : "Pengiriman gagal:\n") + lbl[code] + "\n\n" + lastText);
}

void connect() {
  while (WiFi.status() != WL_CONNECTED) { WiFi.begin(WIFI_SSID, WIFI_PASS); delay(3000); }
  while (!mqtt.connected()) {
    if (mqtt.connect(NODE_ID, MQTT_USER, MQTT_PASS)) {
      mqtt.subscribe(topic("down", "alert").c_str(), 1);
      mqtt.subscribe(topic("down", "sound").c_str(), 1);
      show("Tersambung\n" + lastText);
    } else delay(5000);
  }
}

void setup() {
  pinMode(PIN_BUZZER, OUTPUT); pinMode(PIN_RELAY, OUTPUT);
  digitalWrite(PIN_RELAY, LOW);
  esp_timer_create_args_t relayTimerArgs{};
  relayTimerArgs.callback = relayOff;
  relayTimerArgs.name = "kentongan-relay";
  if (esp_timer_create(&relayTimerArgs, &relayTimer) != ESP_OK) relayTimer = nullptr;
  pinMode(PIN_BTN_ANN, INPUT_PULLUP); pinMode(PIN_BTN_REP, INPUT_PULLUP);
  Wire.begin(); oled.begin(SSD1306_SWITCHCAPVCC, 0x3C); show("Kentongan Mesh\nMAGMA-PVMBG\nbukan kanal resmi");
  net.setCACert(MQTT_CA_PEM);     // TLS wajib
  mqtt.setServer(MQTT_HOST, MQTT_PORT); mqtt.setCallback(onMessage); mqtt.setBufferSize(512);
  connect();
}

void loop() {
  if (!mqtt.connected()) connect();
  mqtt.loop();
  unsigned long now = millis();
  if (digitalRead(PIN_BTN_ANN) == LOW) { delay(40); if (digitalRead(PIN_BTN_ANN) == LOW && lastAlertId.length() && !lastAlertSimulated) relayOn(); while (digitalRead(PIN_BTN_ANN) == LOW) delay(10); }
  if (digitalRead(PIN_BTN_REP) == LOW) {
    delay(40);
    if (digitalRead(PIN_BTN_REP) == LOW) { if (!repPresses) repFirst = now; repPresses++; while (digitalRead(PIN_BTN_REP) == LOW) delay(10); }
  }
  if (repPresses && now - repFirst > 1500) { sendReport(constrain(repPresses, 1, 3)); repPresses = 0; }
  if (now - lastTelemetry > TELEMETRY_MS) {
    lastTelemetry = now; JsonDocument d; d["battery"] = 100; publish("node", d);   // catu PLN/aki: isi dari ADC bila ada
  }
}
