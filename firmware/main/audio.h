#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "clips.h"

// Called ~30 times a second while sound plays: loudness 0..100 (0 = silence, also sent when a clip ends).
typedef void (*audio_level_cb_t)(int level);

// Start the speaker and the playback task. on_level may be NULL.
void audio_init(audio_level_cb_t on_level);
// Play a clip now, cutting off whatever is playing. Safe to call from any task.
void audio_play(const clip_t *clip);
// True while a clip is playing.
bool audio_is_playing(void);
