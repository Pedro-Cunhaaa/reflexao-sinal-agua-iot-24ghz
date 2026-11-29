#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>

uint8_t broadcast[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
uint32_t sequencia = 0;
const int8_t potenciaTx = 40;

void setup() {
    Serial.begin(115200);
    delay(1000);
    WiFi.mode(WIFI_STA);
    esp_now_init();
    esp_wifi_set_max_tx_power(potenciaTx);
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, broadcast, 6);
    esp_now_add_peer(&peer);
    Serial.println("TX pronto");
}

void loop() {
    esp_now_send(broadcast, (uint8_t*)&sequencia, 4);
    sequencia++;
    delay(100);
}
