#include <esp_now.h>
#include <WiFi.h>
#include <esp_wifi.h>

typedef struct __attribute__((packed)) {
    uint32_t sequencia;
} pacote_t;

void aoReceberDados(const esp_now_recv_info_t *info, const uint8_t *dados, int tamanho) {
    pacote_t pacote;
    memcpy(&pacote, dados, sizeof(pacote));
    int rssi = info->rx_ctrl->rssi;
    Serial.printf("%lu,%d,%lu\n", pacote.sequencia, rssi, millis());
}

void setup() {
    Serial.begin(115200);
    WiFi.mode(WIFI_STA);
    WiFi.disconnect();

    esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

    if (esp_now_init() != ESP_OK) {
        Serial.println("Erro ao iniciar ESP-NOW");
        return;
    }

    esp_now_register_recv_cb(aoReceberDados);

    Serial.println("sequencia,rssi,tempo_ms");
}

void loop() {
}
