// Voice clips embedded in the firmware: raw 16 kHz 16-bit mono PCM, one per line of voice/lines.tsv,
// each with the mood and face cues DORA performs it with (voice/cues.tsv) and its mouth shapes.
// The table (clips.c) and the audio (clips/*.pcm) are made by tools/make_clips.py; without them the build uses the
// default voice in default/.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "face.h"

typedef enum { CUE_EXPR, CUE_MOOD } cue_kind_t;

typedef struct {
    uint16_t t_ms, dur_ms;   // from the start of the clip; dur_ms only for expressions
    uint8_t kind;            // cue_kind_t
    uint8_t val;             // expr_t or mood_t
} cue_t;

typedef struct {
    uint16_t t_ms;           // from the start of the clip
    char shape;              // Rhubarb mouth shape 'A'..'H', 'X' = rest; holds until the next one
} mouth_cue_t;

typedef struct {
    const char *name;        // the line's id, e.g. "yell1"
    const uint8_t *start, *end;
    mood_t mood;             // the mood DORA shows while saying it
    const cue_t *cues;
    int cue_count;
    const mouth_cue_t *mouth;
    int mouth_count;
} clip_t;

extern const clip_t CLIPS[];
extern const int CLIPS_COUNT;

// The clip with this id, or NULL.
const clip_t *clip_find(const char *name);
