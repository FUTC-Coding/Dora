// DORA's firmware: draws the pet, polls the server for its mood and lines (net.c), and performs voice
// clips: the face takes the clip's mood, expressions timed to its words and mouth shapes.
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "esp_timer.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_check.h"
#include "esp_lvgl_port.h"
#include "esp_random.h"
#include "board.h"
#include "face.h"
#include "audio.h"
#include "net.h"

static const char *TAG = "dora";

static esp_lcd_panel_io_handle_t s_io;
static esp_lcd_panel_handle_t s_panel;

static void lvgl_init(void)
{
    const lvgl_port_cfg_t cfg = {
        .task_priority = 4, .task_stack = 8192, .task_affinity = -1,
        .task_max_sleep_ms = 500, .timer_period_ms = 5 };
    ESP_ERROR_CHECK(lvgl_port_init(&cfg));

    const lvgl_port_display_cfg_t disp_cfg = {
        .io_handle = s_io, .panel_handle = s_panel,
        .buffer_size = LCD_H_RES * LCD_DRAW_BUF_ROWS, .double_buffer = true,
        .hres = LCD_H_RES, .vres = LCD_V_RES, .monochrome = false,
        .rotation = { .swap_xy = false, .mirror_x = false, .mirror_y = false },
        .flags = { .buff_dma = true, .swap_bytes = true } };
    lvgl_port_add_disp(&disp_cfg);
}

static mood_t s_mood = MOOD_HAPPY;   // the mood the server (or the button) wants

/* ---------- performing a clip ----------
 * The performer switches to the clip's mood, starts the audio, fires each cue when the playback reaches
 * it, and afterwards goes back to s_mood. A new clip cuts the current one off. */

#define PERFORM_HOLD_MS 600   // keep the clip's face this long after the voice stops

static QueueHandle_t s_perform_q;
static bool s_performing;
static SemaphoreHandle_t s_lock;   // for s_mood and s_performing, together with the face they decide on

static void perform(const clip_t *clip)
{
    if (clip) xQueueOverwrite(s_perform_q, &clip);
}

static void perform_task(void *arg)
{
    const clip_t *clip;
    xQueueReceive(s_perform_q, &clip, portMAX_DELAY);
    while (1) {
        ESP_LOGI(TAG, "performing %s (%s, %d cues, %d mouth shapes)", clip->name, face_mood_name(clip->mood),
                 clip->cue_count, clip->mouth_count);
        xSemaphoreTake(s_lock, portMAX_DELAY);
        s_performing = true;
        face_set_mood(clip->mood);
        xSemaphoreGive(s_lock);
        audio_play(clip);
        int64_t asked = esp_timer_get_time() / 1000, started = -1, stopped = -1;
        int next = 0, next_mouth = 0;
        bool cut = false;
        face_set_viseme(0);
        while (1) {
            if (xQueueReceive(s_perform_q, &clip, pdMS_TO_TICKS(10))) { cut = true; break; }
            int64_t now = esp_timer_get_time() / 1000;
            bool playing = audio_is_playing();
            if (started < 0) {
                if (playing) started = now;
                else if (now - asked > 500) break;   // never started
                else continue;
            }
            for (; next < clip->cue_count && clip->cues[next].t_ms <= now - started; next++) {
                const cue_t *c = &clip->cues[next];
                if (c->kind == CUE_MOOD) face_set_mood((mood_t)c->val);
                else face_express((expr_t)c->val, c->dur_ms);
            }
            for (; next_mouth < clip->mouth_count && clip->mouth[next_mouth].t_ms <= now - started; next_mouth++)
                face_set_viseme(clip->mouth[next_mouth].shape);
            if (!playing) face_set_viseme(0);
            if (!playing && stopped < 0) stopped = now;
            if (stopped >= 0 && now - stopped > PERFORM_HOLD_MS) break;
        }
        if (cut) continue;   // perform the new clip right away
        xSemaphoreTake(s_lock, portMAX_DELAY);
        s_performing = false;
        face_set_mood(s_mood);
        xSemaphoreGive(s_lock);
        xQueueReceive(s_perform_q, &clip, portMAX_DELAY);
    }
}

// A random clip whose id starts with "yell", not the same one twice in a row. NULL if there is none.
static const clip_t *random_yell(void)
{
    static const clip_t *last;
    const clip_t *pick = NULL;
    int seen = 0;
    for (int i = 0; i < CLIPS_COUNT; i++) {
        if (strncmp(CLIPS[i].name, "yell", 4) != 0 || &CLIPS[i] == last) continue;
        if (esp_random() % ++seen == 0) pick = &CLIPS[i];
    }
    if (pick) last = pick;   // if there's only one, say it again
    return last;
}

// Change mood; entering FURIOUS yells. The face of a clip stays until the clip is over, unless the button changes it.
static void set_mood(mood_t mood, const char *why, bool now)
{
    xSemaphoreTake(s_lock, portMAX_DELAY);
    s_mood = mood;
    ESP_LOGI(TAG, "mood -> %s (%s)", face_mood_name(mood), why);
    if (now || !s_performing) face_set_mood(mood);
    if (mood == MOOD_FURIOUS) perform(random_yell());
    xSemaphoreGive(s_lock);
}

static void on_server_mood(int mood) { set_mood((mood_t)mood, "server", false); }

static void on_server_say(const char *name)
{
    const clip_t *clip = clip_find(name);
    if (clip) perform(clip);
    else ESP_LOGW(TAG, "server asked for unknown clip \"%s\"", name);
}

// BOOT button (active low): each press moves to the next mood, to try the moods without a server.
// The server's mood takes over again the next time it changes. The case covers the button.
static void button_task(void *arg)
{
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << PIN_BOOT_BTN, .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE };
    ESP_ERROR_CHECK(gpio_config(&io));

    int last = 1;
    while (1) {
        int now = gpio_get_level(PIN_BOOT_BTN);
        if (last == 1 && now == 0) set_mood((s_mood + 1) % MOOD_COUNT, "button", true);
        last = now;
        vTaskDelay(pdMS_TO_TICKS(30));   // also debounces
    }
}

void app_main(void)
{
    ESP_LOGI(TAG, "DORA starting");

    board_lcd_init(&s_io, &s_panel);
    lvgl_init();
    if (lvgl_port_lock(0)) { face_create(); lvgl_port_unlock(); }
    board_backlight_set(100);
    audio_init(face_set_voice_level);
    s_perform_q = xQueueCreate(1, sizeof(const clip_t *));
    s_lock = xSemaphoreCreateMutex();
    xTaskCreate(perform_task, "perform", 3072, NULL, 5, NULL);
    perform(clip_find("boot"));
    xTaskCreate(button_task, "button", 3072, NULL, 5, NULL);
    net_start(on_server_mood, on_server_say);
}
