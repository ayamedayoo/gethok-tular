// Salin menjadi secrets.h lalu isi. secrets.h sudah masuk .gitignore.
#pragma once
#define WIFI_SSID   "nama-wifi-balai-desa"
#define WIFI_PASS   "..."
#define MQTT_HOST   "mqtt.contoh.id"
#define MQTT_PORT   8883
#define MQTT_USER   "node-3404170-wifi-kalitengah"  // node-<REGION_ID>-<NODE_ID>
#define MQTT_PASS   "..."
#define NODE_ID     "wifi-kalitengah"
#define REGION_ID   "3404170"            // id kecamatan (Cangkringan)
// #define NODE_LAT -7.5880                // opsional, lokasi node untuk laporan "jalan putus"
// #define NODE_LNG 110.4620
static const char MQTT_CA_PEM[] = R"(-----BEGIN CERTIFICATE-----
...sertifikat CA broker...
-----END CERTIFICATE-----)";
