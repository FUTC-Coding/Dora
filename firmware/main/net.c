// WiFi + polling the anger endpoint. The server answers {"mood": 0..3, "say": "<clip id>", "say_n": N};
// mood changes are reported, and the clip whenever say_n changes (so the same clip can be asked for twice).
#include "net.h"
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_http_client.h"
#include "esp_crt_bundle.h"
#include "nvs_flash.h"
#include "cJSON.h"

#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "Copy firmware/main/secrets.example.h to secrets.h and fill it in"
#endif

#define POLL_MS 500   // a tiny keep-alive GET
#define STALE_S 30    // out of touch for longer than this: what she was asked to say meanwhile is old news
#define GOT_IP  BIT0

static const char *TAG = "net";
static EventGroupHandle_t s_events;
static net_mood_cb_t s_on_mood;
static net_say_cb_t s_on_say;

/* ---------- WiFi ---------- */

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        xEventGroupClearBits(s_events, GOT_IP);
        wifi_event_sta_disconnected_t *d = data;
        ESP_LOGW(TAG, "WiFi lost or not joined (reason %d), retrying", d->reason);
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *e = data;
        ESP_LOGI(TAG, "WiFi up, IP " IPSTR, IP2STR(&e->ip_info.ip));
        xEventGroupSetBits(s_events, GOT_IP);
    }
}

static void wifi_start(void)
{
    esp_err_t err = nvs_flash_init();   // WiFi keeps calibration data in NVS
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));

    wifi_config_t cfg = { 0 };
    // these fields needn't be 0-terminated: an SSID may be 32 bytes long, a key given in hex 64
    _Static_assert(sizeof WIFI_SSID - 1 <= sizeof cfg.sta.ssid, "WIFI_SSID is too long");
    _Static_assert(sizeof WIFI_PASSWORD - 1 <= sizeof cfg.sta.password, "WIFI_PASSWORD is too long");
    memcpy(cfg.sta.ssid, WIFI_SSID, sizeof WIFI_SSID - 1);
    memcpy(cfg.sta.password, WIFI_PASSWORD, sizeof WIFI_PASSWORD - 1);
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &cfg));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_LOGI(TAG, "joining WiFi \"%s\"", WIFI_SSID);
}

/* ---------- polling ---------- */

typedef struct {
    char buf[256];
    int len;
} resp_t;

static esp_err_t on_http(esp_http_client_event_t *e)
{
    resp_t *r = e->user_data;
    if (e->event_id == HTTP_EVENT_ON_DATA) {
        int n = e->data_len;
        if (n > (int)sizeof r->buf - 1 - r->len) n = sizeof r->buf - 1 - r->len;
        memcpy(r->buf + r->len, e->data, n);
        r->len += n;
    }
    return ESP_OK;
}

// Returns the mood (-1 if the answer is bad); fills say/say_n when the server sends them (say_n -1 if not).
static int parse(const char *body, char *say, size_t say_size, int64_t *say_n)
{
    int mood = -1;
    *say_n = -1;
    cJSON *j = cJSON_Parse(body);
    const cJSON *m = cJSON_GetObjectItem(j, "mood");
    if (cJSON_IsNumber(m) && m->valueint >= 0 && m->valueint <= 3) mood = m->valueint;
    const cJSON *s = cJSON_GetObjectItem(j, "say"), *n = cJSON_GetObjectItem(j, "say_n");
    if (cJSON_IsString(s) && cJSON_IsNumber(n)) {
        strlcpy(say, s->valuestring, say_size);
        *say_n = (int64_t)n->valuedouble;
    }
    cJSON_Delete(j);
    return mood;
}

static void poll_task(void *arg)
{
    static resp_t resp;
    esp_http_client_config_t cfg = {
        .url = ANGER_URL, .timeout_ms = 3000, .keep_alive_enable = true,
#ifdef ANGER_CERT   // trust exactly the server's self-signed certificate (issued to "dora", not to its address)
        .cert_pem = ANGER_CERT, .common_name = "dora",
#else
        .crt_bundle_attach = esp_crt_bundle_attach,
#endif
        .event_handler = on_http, .user_data = &resp };
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    esp_http_client_set_header(client, "Authorization", "Bearer " ANGER_TOKEN);

    int last_mood = -1;
    int64_t last_say_n = -1, last_ok = 0;
    bool reachable = false;
    char say[32] = "";
    while (1) {
        xEventGroupWaitBits(s_events, GOT_IP, pdFALSE, pdTRUE, portMAX_DELAY);
        resp.len = 0;
        esp_err_t err = esp_http_client_perform(client);
        if (err != ESP_OK) esp_http_client_close(client);   // else it keeps reading from the dead connection forever
        int status = esp_http_client_get_status_code(client);
        resp.buf[resp.len] = 0;
        int64_t say_n = -1;
        int mood = (err == ESP_OK && status == 200) ? parse(resp.buf, say, sizeof say, &say_n) : -1;

        if (mood >= 0 && !reachable) ESP_LOGI(TAG, "anger server reachable");
        if (mood < 0 && (reachable || last_mood < 0)) {
            if (err != ESP_OK) ESP_LOGW(TAG, "can't reach %s (%s)", ANGER_URL, esp_err_to_name(err));
            else ESP_LOGW(TAG, "anger server answered HTTP %d: %s", status, resp.buf);
        }
        reachable = mood >= 0;

        if (mood >= 0 && mood != last_mood) {
            last_mood = mood;
            s_on_mood(mood);
        }
        int64_t now = esp_timer_get_time() / 1000000;
        // the first answer after a reboot or a long outage only sets the counter: don't say something old
        if (now - last_ok > STALE_S) last_say_n = -1;
        if (mood >= 0) last_ok = now;
        if (say_n >= 0 && say_n != last_say_n) {
            if (last_say_n >= 0 && s_on_say && say[0]) s_on_say(say);   // no clip: the server restarted
            last_say_n = say_n;
        }
        vTaskDelay(pdMS_TO_TICKS(POLL_MS));
    }
}

void net_start(net_mood_cb_t on_mood, net_say_cb_t on_say)
{
    s_on_mood = on_mood;
    s_on_say = on_say;
    s_events = xEventGroupCreate();
    wifi_start();
    xTaskCreate(poll_task, "poll", 8192, NULL, 4, NULL);
}
