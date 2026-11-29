#include <WiFi.h>
#include <esp_now.h>

void aoReceber(const esp_now_recv_info_t *info, const uint8_t *dados, int tamanho) {
    if (tamanho < 4) {
        return;
    }
    uint32_t sequencia;
    memcpy(&sequencia, dados, 4);
    Serial.printf("%lu,%d,%lu\n", sequencia, info->rx_ctrl->rssi, millis());
}

void setup() {
    Serial.begin(115200);
    delay(1000);
    WiFi.mode(WIFI_STA);
    esp_now_init();
    esp_now_register_recv_cb(aoReceber);
    Serial.println("RX pronto");
}

void loop() {
}
