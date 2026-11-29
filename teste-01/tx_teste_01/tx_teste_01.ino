#include <esp_now.h>
#include <WiFi.h>
#include <esp_wifi.h>

typedef struct __attribute__((packed)) {
    uint32_t sequencia;
} pacote_t;

uint8_t enderecoBroadcast[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
pacote_t pacote;
uint32_t sequencia = 0;

const int intervaloMs = 100;
const int8_t potenciaTx = 40;

void setup() {
    Serial.begin(115200);
    WiFi.mode(WIFI_STA);
    WiFi.disconnect();

    esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

    if (esp_now_init() != ESP_OK) {
        Serial.println("Erro ao iniciar o ESP-NOW");
        return;
    }

    esp_wifi_set_max_tx_power(potenciaTx);

    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, enderecoBroadcast, 6);
    peer.channel = 1;
    peer.encrypt = false;
    esp_now_add_peer(&peer);
}

void loop() {
    pacote.sequencia = sequencia;
    esp_now_send(enderecoBroadcast, (uint8_t*)&pacote, sizeof(pacote));
    sequencia++;
    delay(intervaloMs);
}
