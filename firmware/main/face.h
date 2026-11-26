#pragma once

typedef enum {
    MOOD_HAPPY = 0,
    MOOD_ANNOYED,
    MOOD_ANGRY,
    MOOD_FURIOUS,   // yelling
    MOOD_COUNT
} mood_t;

// Short expressions on top of the mood. The first group are poses (one at a time); the last three are
// overlays, which play alongside a pose.
typedef enum {
    EXPR_NONE = 0,
    EXPR_EYEROLL,
    EXPR_SIDEEYE,
    EXPR_SQUINT,
    EXPR_WIDE,      // shocked: big eyes, raised brows, small "o", a little hop
    EXPR_SMUG,      // half-lidded, one brow up, lopsided smile
    EXPR_SIGH,      // breathes in, then slumps with droopy lids
    EXPR_TILT,      // head tilt (random side)
    EXPR_LEAN,      // leans in: bigger eyes, closer
    EXPR_SWEAT,     // overlay: sweat drop slides down the temple
    EXPR_VEIN,      // overlay: throbbing anger vein
    EXPR_STEAM,     // overlay: steam puffs out of the head
    EXPR_COUNT
} expr_t;

// Build the pet on the active LVGL screen. Call with the LVGL lock held.
void face_create(void);
// Change the pet's mood. Takes the LVGL lock itself.
void face_set_mood(mood_t mood);
const char *face_mood_name(mood_t mood);
// Current voice loudness 0..100; the mouth follows it. Cheap and lock-free: call from the audio task.
void face_set_voice_level(int level);
// Mouth shape while a clip plays, from Rhubarb Lip Sync: 'A' closed (M B P), 'B' teeth (K S T EE),
// 'C' open (EH AE), 'D' wide open (AA), 'E' round (AO ER), 'F' pucker (UW OW W), 'G' F/V, 'H' L,
// 'X' rest. 0 = no shapes: the mouth follows the loudness instead. Lock-free, call from any task.
void face_set_viseme(char shape);

// Play an expression for ms milliseconds (it eases in and out). Safe to call from any task.
void face_express(expr_t e, int ms);
const char *face_expr_name(expr_t e);
