// Speaker playback: one task writes clips to the ES8311 in small chunks, so a new clip can cut in.
#include "audio.h"
#include <math.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "board.h"

#define CHUNK_BYTES 1024   // 32 ms at 16 kHz mono
#define FULL_RMS    9000   // RMS that counts as level 100 (clips are normalised to 0.8 of full scale)
#define GATE        8      // below this the mouth closes, so syllables read as separate

static const char *TAG = "audio";
static esp_codec_dev_handle_t s_codec;
static QueueHandle_t s_requests;   // length 1: the newest request wins
static audio_level_cb_t s_on_level;
static volatile bool s_playing;

// Loudness of one chunk, 0..100: instant attack, quick release so the mouth snaps shut between syllables.
static int chunk_level(const int16_t *s, size_t n, int prev)
{
    int64_t sum = 0;
    for (size_t i = 0; i < n; i++) sum += (int32_t)s[i] * s[i];
    int rms = n ? (int)sqrtf((float)(sum / (int64_t)n)) : 0;
    int level = rms * 100 / FULL_RMS;
    if (level > 100) level = 100;
    int decayed = prev * 55 / 100;
    if (level < decayed) level = decayed;
    return level < GATE ? 0 : level;
}

static void audio_task(void *arg)
{
    const clip_t *clip;
    while (1) {
        xQueueReceive(s_requests, &clip, portMAX_DELAY);
        ESP_LOGI(TAG, "playing %s", clip->name);
        s_playing = true;
        int level = 0;
        for (const uint8_t *p = clip->start; p < clip->end; p += CHUNK_BYTES) {
            if (uxQueueMessagesWaiting(s_requests)) break;   // cut off by a newer clip
            size_t n = clip->end - p < CHUNK_BYTES ? clip->end - p : CHUNK_BYTES;
            level = chunk_level((const int16_t *)p, n / 2, level);
            esp_codec_dev_write(s_codec, (void *)p, n);   // returns once queued; the mouth leads by the DMA buffer (~tens of ms)
            if (s_on_level) s_on_level(level);
        }
        if (s_on_level) s_on_level(0);
        s_playing = false;
    }
}

void audio_init(audio_level_cb_t on_level)
{
    s_on_level = on_level;
    s_codec = board_audio_init();
    s_requests = xQueueCreate(1, sizeof(const clip_t *));
    xTaskCreate(audio_task, "audio", 4096, NULL, 6, NULL);
}

void audio_play(const clip_t *clip)
{
    if (s_requests && clip) xQueueOverwrite(s_requests, &clip);
}

bool audio_is_playing(void) { return s_playing; }
