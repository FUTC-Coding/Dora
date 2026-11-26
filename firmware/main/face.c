// The pet: a face (eyes, lids, brows, cheeks, mouth) on a screen whose colour shows its mood.
// All coordinates below are inside the 200x200 face box (its centre is 100,100).
//
// Three layers, all applied by one 30 fps frame callback (frame_cb), so they never fight:
//   mood        colour, eye shape, brows, resting mouth, idle motion (face_set_mood)
//   expression  a short pose on top of the mood: eye-roll, side-eye, squint, wide eyes, smug, sigh,
//               head tilt, lean in (face_express). One at a time; a new one replaces the old.
//   overlay     sweat drop, anger vein, steam. Separate slot, so it can play together with a pose.
// Plus blinking and lip sync: mouth shapes from Rhubarb (face_set_viseme) while a clip plays, else the
// mouth opens with the loudness (face_set_voice_level).
#include "face.h"
#include <math.h>
#include "lvgl.h"
#include "esp_lvgl_port.h"

#define C_INK     lv_color_hex(0x1C1424)   // eyes, brows, mouth lines

#define FACE_SIZE 200
#define EYE_W     30
#define EYE_DX    40     // eye centre offset from the face centre
#define EYE_DY    (-20)
#define FACE_Y    10     // face box offset from the screen centre

typedef struct {
    uint32_t bg;     // screen colour
    int eye_h;       // eye height (smaller = squinting)
} mood_style_t;

static const mood_style_t STYLE[MOOD_COUNT] = {
    [MOOD_HAPPY]   = { 0x7BE0A6, 40 },
    [MOOD_ANNOYED] = { 0xF4D35E, 26 },
    [MOOD_ANGRY]   = { 0xFF8C42, 32 },
    [MOOD_FURIOUS] = { 0xFF3B3B, 28 },
};

// Brows per mood: { {left outer, left inner}, {right inner, right outer} }. HAPPY has none, but an
// expression can show NEUTRAL ones (raised in surprise, say).
static const lv_point_precise_t BROW[MOOD_COUNT][2][2] = {
    [MOOD_HAPPY]   = { { {42, 44}, {80, 40} }, { {120, 40}, {158, 44} } },
    [MOOD_ANNOYED] = { { {40, 50}, {80, 50} }, { {120, 50}, {160, 50} } },
    [MOOD_ANGRY]   = { { {38, 38}, {82, 54} }, { {118, 54}, {162, 38} } },
    [MOOD_FURIOUS] = { { {34, 28}, {84, 58} }, { {116, 58}, {166, 28} } },
};
static const lv_point_precise_t FLAT_MOUTH[2] = { {80, 138}, {120, 138} };

// Talking mouth and anime mouth sizes (face box coordinates).
#define TALK_W       46
#define TALK_MIN_H   8
#define TALK_MAX_H   44
#define ANIME_W      172
#define ANIME_TOP    108   // top edge when clenched
#define ANIME_MIN_H  36    // teeth clenched
#define ANIME_PEAK_TOP 42  // top edge at a full peak: the mouth grows upward too...
#define ANIME_PEAK_BOTTOM 226  // ...and down to the bottom edge of the screen
#define EYES_PEAK_LIFT 58  // how far eyes and brows rise at a full peak
#define TALK_HOLD_MS 250   // keep the talking mouth between syllables
#define BLINK_CLOSE_MS 70
#define BLINK_OPEN_MS  90
#define EASE_IN_MS   160   // expressions ease in and out
#define EASE_OUT_MS  260
#define VEIN_BOX     52    // the vein's arcs throb up to 21 px; 2x(21+1)+margin

typedef enum { MOUTH_MOOD, MOUTH_SMUG, MOUTH_O, MOUTH_SIDE, MOUTH_SAD } mouth_t;

// Talking mouth per Rhubarb shape: size, upper-teeth height, tongue. Index 'A'..'H', then 'X'.
typedef struct { int w, h, teeth; bool tongue; } viseme_t;
static const viseme_t VISEME[9] = {
    { 34,  6, 0, false },   // A  closed: M B P
    { 46, 14, 7, false },   // B  teeth together: K S T EE
    { 44, 24, 6, false },   // C  open: EH AE
    { 50, 40, 7, true  },   // D  wide open: AA
    { 32, 26, 0, false },   // E  rounded: AO ER
    { 18, 18, 0, false },   // F  puckered: UW OW W
    { 40, 14, 9, false },   // G  upper teeth on the lip: F V
    { 42, 26, 6, true  },   // H  tongue up: L
    { 34,  6, 0, false },   // X  rest (only shown briefly, then the mood's mouth)
};
#define VISEME_EASE 0.6f    // per frame, so shapes blend instead of popping
#define LOUD_OPEN   0.8f    // how far loudness may open a B/G/X mouth (fraction of the full talking mouth)

// A pose: offsets from the mood's face. Everything is 0 for "just the mood".
typedef struct {
    int gx, gy;           // gaze: both eyes move (px)
    int eye_w, eye_h;     // eye size change (px)
    int lid;              // upper lids cover this % of the eye
    int brow_dy;          // both brows (px, negative = up)
    int brow_inner;       // inner brow ends (px, + = down/angry, - = up/worried)
    int brow_r;           // right brow only (px, negative = up): the sceptical eyebrow
    bool brows;           // show brows even when the mood has none
    int tilt;             // head tilt: left side down, right side up (px)
    int spread;           // eyes and brows move apart (px each)
    int face_dy;          // whole face (px, + = down)
    mouth_t mouth;        // resting mouth override (the talking mouth still wins while talking)
    int mouth_dx;
} pose_t;

static lv_obj_t *s_face, *s_eye[2], *s_lid[2], *s_brow[2], *s_cheek[2];
static lv_obj_t *s_smile, *s_frown, *s_flat, *s_smug, *s_o;
static lv_obj_t *s_talk;             // round mouth that opens with the voice (all moods but furious)
static lv_obj_t *s_teeth, *s_talk_tongue;   // inside the talking mouth, for the Rhubarb shapes
static volatile char s_viseme;       // Rhubarb shape, 0 = follow the loudness
static float s_mw = TALK_W, s_mh = TALK_MIN_H, s_mt;   // talking mouth size and teeth, eased
static lv_obj_t *s_anime, *s_tongue; // huge rectangular anime mouth (furious)
static lv_obj_t *s_sweat, *s_vein, *s_vein_arc[4], *s_steam[6];
static lv_point_precise_t s_brow_pts[2][2];
static mood_t s_mood = MOOD_HAPPY;
static volatile int s_voice;         // loudness 0..100, written by the audio task
static uint32_t s_last_voice;        // tick when the voice was last above 0
static bool s_talking;
static uint32_t s_blink_at, s_next_blink;
static mouth_t s_mouth = MOUTH_MOOD;

static expr_t s_expr = EXPR_NONE, s_overlay = EXPR_NONE;
static uint32_t s_expr_start, s_expr_ms, s_ovl_start, s_ovl_ms;
static int s_sign = 1;               // which way side-eye / tilt goes this time
static bool s_expr_spoke;            // DORA talked during this expression: drop its surprised "o" mouth

/* ---------- helpers ---------- */

static lv_obj_t *blob(lv_obj_t *parent, int w, int h, uint32_t color, int radius)
{
    lv_obj_t *o = lv_obj_create(parent);
    lv_obj_remove_style_all(o);
    lv_obj_set_scrollable(o, false);
    lv_obj_set_clickable(o, false);
    lv_obj_set_size(o, w, h);
    lv_obj_set_style_radius(o, radius, 0);
    lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
    lv_obj_set_style_bg_color(o, lv_color_hex(color), 0);
    return o;
}

static lv_obj_t *ink_line(lv_obj_t *parent, int width)
{
    lv_obj_t *l = lv_line_create(parent);
    lv_obj_set_pos(l, 0, 0);   // points are body coordinates
    lv_obj_set_style_line_width(l, width, 0);
    lv_obj_set_style_line_color(l, C_INK, 0);
    lv_obj_set_style_line_rounded(l, true, 0);
    return l;
}

static lv_obj_t *arc(lv_obj_t *parent, int size, int start, int end, int width, lv_color_t color)
{
    lv_obj_t *a = lv_arc_create(parent);
    lv_obj_set_size(a, size, size);
    lv_arc_set_bg_angles(a, start, end);
    lv_obj_remove_style(a, NULL, LV_PART_KNOB);
    lv_obj_set_clickable(a, false);
    lv_obj_set_style_pad_all(a, 0, 0);
    lv_obj_set_style_bg_opa(a, LV_OPA_TRANSP, 0);
    lv_obj_set_style_arc_opa(a, LV_OPA_TRANSP, LV_PART_INDICATOR);
    lv_obj_set_style_arc_width(a, width, LV_PART_MAIN);
    lv_obj_set_style_arc_color(a, color, LV_PART_MAIN);
    lv_obj_set_style_arc_rounded(a, true, LV_PART_MAIN);
    return a;
}

static lv_obj_t *mouth_arc(lv_obj_t *parent, int start, int end, int dy)
{
    lv_obj_t *a = arc(parent, 70, start, end, 8, C_INK);
    lv_obj_align(a, LV_ALIGN_CENTER, 0, dy);
    return a;
}

static void show(lv_obj_t *o, bool on)
{
    lv_obj_set_hidden(o, !on);
}

static void set_translate_x(void *o, int32_t v) { lv_obj_set_style_translate_x(o, v, 0); }
static void set_translate_y(void *o, int32_t v) { lv_obj_set_style_translate_y(o, v, 0); }

static void loop_anim(lv_obj_t *obj, lv_anim_exec_xcb_t cb, int from, int to, uint32_t ms)
{
    lv_anim_t a;
    lv_anim_init(&a);
    lv_anim_set_var(&a, obj);
    lv_anim_set_exec_cb(&a, cb);
    lv_anim_set_values(&a, from, to);
    lv_anim_set_duration(&a, ms);
    lv_anim_set_reverse_duration(&a, ms);
    lv_anim_set_repeat_count(&a, LV_ANIM_REPEAT_INFINITE);
    lv_anim_set_path_cb(&a, lv_anim_path_ease_in_out);
    lv_anim_start(&a);
}

static float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }
static float smooth(float t) { t = clampf(t, 0, 1); return t * t * (3 - 2 * t); }

// 0..1: eases in over EASE_IN_MS, holds, eases out over the last EASE_OUT_MS.
static float envelope(uint32_t t, uint32_t dur)
{
    if (t >= dur) return 0;
    return smooth(fminf((float)t / EASE_IN_MS, (float)(dur - t) / EASE_OUT_MS));
}

/* ---------- names ---------- */

const char *face_mood_name(mood_t mood)
{
    static const char *names[MOOD_COUNT] = { "happy", "annoyed", "angry", "furious" };
    return mood < MOOD_COUNT ? names[mood] : "?";
}

const char *face_expr_name(expr_t e)
{
    static const char *names[EXPR_COUNT] = {
        "none", "eye-roll", "side-eye", "squint", "wide eyes", "smug", "sigh", "head tilt", "lean in",
        "sweat drop", "anger vein", "steam" };
    return e < EXPR_COUNT ? names[e] : "?";
}

/* ---------- expressions ---------- */

// The pose for expression e, t ms into it (of dur), at strength k (0..1, from the envelope).
static void expr_pose(expr_t e, uint32_t t, uint32_t dur, float k, pose_t *p)
{
    float u = (float)t / dur;
    switch (e) {
    case EXPR_EYEROLL: {
        // "Ugh": brows pull down, a quick sweep from left over the top to the right with a little head
        // toss, then a flat, unimpressed side-look. (Ending in heavy lids with raised brows read as tired.)
        float a = smooth((u - 0.08f) / 0.37f);            // the sweep: 8 % .. 45 %
        float ang = (float)M_PI * (1 - a);                 // pi (left) -> 0 (right), over the top
        float settle = smooth((u - 0.45f) / 0.15f);        // up-right -> level side-look
        p->gx = (int)((13 * cosf(ang) * (1 - settle) + 9 * settle) * k);
        p->gy = (int)(((-9 - 6 * sinf(ang)) * (1 - settle) + 1 * settle) * k);
        float toss = sinf((float)M_PI * clampf((u - 0.08f) / 0.45f, 0, 1));   // head goes back and over, then returns
        p->face_dy = (int)(-5 * toss * k);
        p->tilt = (int)(5 * toss * k);
        p->lid = (int)((15 + 18 * settle) * k);
        p->brow_inner = (int)(7 * k);
        p->brow_dy = (int)(3 * k);
        p->brows = true;
        p->mouth = MOUTH_SIDE;
        p->mouth_dx = (int)(8 * k);
        break;
    }
    case EXPR_SIDEEYE:
        p->gx = (int)(12 * s_sign * k);
        p->gy = (int)(2 * k);
        p->lid = (int)(45 * k);
        p->brow_dy = (int)(4 * k);
        p->brow_inner = (int)(4 * k);
        p->mouth = MOUTH_SIDE;
        p->mouth_dx = (int)(10 * s_sign * k);
        break;
    case EXPR_SQUINT:
        p->lid = (int)(55 * k);
        p->eye_w = (int)(4 * k);
        p->brow_dy = (int)(8 * k);
        p->brow_inner = (int)(6 * k);
        p->brows = true;
        p->mouth = MOUTH_SIDE;
        break;
    case EXPR_WIDE: {
        float jump = t < 220 ? sinf((float)M_PI * t / 220) : 0;   // a quick hop at the start
        p->eye_w = (int)(10 * k);
        p->eye_h = (int)(14 * k);
        p->brow_dy = (int)(-16 * k);
        p->brow_inner = (int)(-4 * k);
        p->brows = true;
        p->face_dy = (int)(-10 * jump);
        p->mouth = MOUTH_O;
        break;
    }
    case EXPR_SMUG:
        p->lid = (int)(40 * k);
        p->gx = (int)(-4 * k);
        p->brow_r = (int)(-12 * k);
        p->brows = true;
        p->tilt = (int)(-3 * k);
        p->mouth = MOUTH_SMUG;
        break;
    case EXPR_SIGH: {
        // breathe in (rise a little), then slump and droop
        float in = u < 0.25f ? sinf((float)M_PI * u / 0.25f * 0.5f) : 1 - smooth((u - 0.25f) / 0.15f);
        float out = smooth((u - 0.25f) / 0.25f) * k;
        p->face_dy = (int)(-5 * in * k + 12 * out);
        p->lid = (int)(50 * out);
        p->brow_inner = (int)(-8 * out);
        p->brows = true;
        p->gy = (int)(4 * out);
        p->mouth = MOUTH_SAD;
        break;
    }
    case EXPR_TILT:
        p->tilt = (int)(9 * s_sign * k);
        p->gx = (int)(3 * s_sign * k);
        p->brow_r = (int)(-4 * k);
        p->brows = true;
        break;
    case EXPR_LEAN:
        p->spread = (int)(7 * k);
        p->face_dy = (int)(8 * k);
        if (s_mood == MOOD_HAPPY) {
            // happy: closer and curious, eyes wide open (the lids made it look annoyed)
            p->eye_w = (int)(9 * k);
            p->eye_h = (int)(12 * k);
        } else {
            // annoyed and up: closer and menacing, eyes narrowed
            p->eye_w = (int)(6 * k);
            p->eye_h = (int)(8 * k);
            p->lid = (int)(25 * k);
            p->brow_inner = (int)(5 * k);
        }
        break;
    default:
        break;
    }
}

// Overlays live on the screen, not in the face box (things sticking out of the box got clipped at its
// edge), so they're placed at the face box's position + their face-box coordinates every frame.
static void overlay_pos(lv_obj_t *o, int x, int y)
{
    lv_area_t f;
    lv_obj_get_coords(s_face, &f);
    lv_obj_set_pos(o, f.x1 + x, f.y1 + y);
}

static void overlays_update(uint32_t now)
{
    expr_t o = s_overlay;
    uint32_t t = now - s_ovl_start;
    float k = o != EXPR_NONE ? envelope(t, s_ovl_ms) : 0;
    if (o != EXPR_NONE && k <= 0 && t >= s_ovl_ms) s_overlay = o = EXPR_NONE;

    show(s_sweat, o == EXPR_SWEAT);
    if (o == EXPR_SWEAT) {
        overlay_pos(s_sweat, 158, 18 + (int)(22 * smooth((float)t / s_ovl_ms)));
        lv_obj_set_style_opa(s_sweat, (lv_opa_t)(255 * k), 0);
    }

    show(s_vein, o == EXPR_VEIN);
    if (o == EXPR_VEIN) {
        float beat = fabsf(sinf((float)t / 1000 * 2 * (float)M_PI * 1.6f));   // throbs ~1.6x a second
        int sz = 16 + (int)(5 * beat * k);
        int c = VEIN_BOX / 2;   // centre of the vein box
        static const int corner[4][2] = { {-1, -1}, {1, -1}, {-1, 1}, {1, 1} };
        for (int i = 0; i < 4; i++) {
            lv_obj_set_size(s_vein_arc[i], sz, sz);
            lv_obj_set_pos(s_vein_arc[i], c + corner[i][0] * (sz / 2 + 1) - sz / 2, c + corner[i][1] * (sz / 2 + 1) - sz / 2);
        }
        overlay_pos(s_vein, 20, -18);
        lv_obj_set_style_opa(s_vein, (lv_opa_t)(255 * k), 0);
    }

    for (int i = 0; i < 6; i++) {
        show(s_steam[i], o == EXPR_STEAM);
        if (o != EXPR_STEAM) continue;
        int side = i < 3 ? -1 : 1;
        float ph = fmodf((float)t / 900 + (i % 3) / 3.0f, 1);
        int sz = 10 + (int)(16 * ph);
        int x = (side < 0 ? 14 : 186) + (int)(side * 14 * ph) - sz / 2;
        int y = 22 - (int)(54 * ph) - sz / 2;
        lv_obj_set_size(s_steam[i], sz, sz);
        overlay_pos(s_steam[i], x, y);
        lv_obj_set_style_opa(s_steam[i], (lv_opa_t)(200 * (1 - ph) * k), 0);
    }
}

/* ---------- the frame ---------- */

// Which mouth is visible: the mood's resting mouth (or the expression's), or the talking mouth while
// the voice plays. Furious always uses the anime mouth (clenched when silent).
static void show_mouths(void)
{
    mood_t m = s_mood;
    bool furious = m == MOOD_FURIOUS;
    bool talk = s_talking && !furious;
    bool rest = !talk && !furious;
    mouth_t mo = s_mouth;
    show(s_smile, rest && mo == MOUTH_MOOD && m == MOOD_HAPPY);
    show(s_flat, rest && (mo == MOUTH_SIDE || (mo == MOUTH_MOOD && m == MOOD_ANNOYED)));
    show(s_frown, rest && (mo == MOUTH_SAD || (mo == MOUTH_MOOD && m == MOOD_ANGRY)));
    show(s_smug, rest && mo == MOUTH_SMUG);
    show(s_o, rest && mo == MOUTH_O);
    show(s_talk, talk);
    show(s_anime, furious);
}

static void frame_cb(lv_timer_t *timer)
{
    uint32_t now = lv_tick_get();

    // voice
    int lvl = s_voice;
    char vis = s_viseme;
    if (lvl > 0 || (vis && vis != 'X')) s_last_voice = now;
    bool talking = lvl > 0 || (s_last_voice && now - s_last_voice < TALK_HOLD_MS);
    bool remouth = talking != s_talking;
    s_talking = talking;

    int open = 0;   // furious: how far the anime mouth is open, 0..100
    if (s_mood == MOOD_FURIOUS) {
        open = lvl * lvl / 100;   // squared: normal speech opens it a bit, only peaks throw it wide
        if (vis == 'A' || vis == 'X') open /= 4;   // lips together (M B P) or a pause: snap mostly shut
        int top = ANIME_TOP - (ANIME_TOP - ANIME_PEAK_TOP) * open / 100;
        int bottom = ANIME_TOP + ANIME_MIN_H + (ANIME_PEAK_BOTTOM - ANIME_TOP - ANIME_MIN_H) * open / 100;
        if (lv_obj_get_height(s_anime) != bottom - top) {
            lv_obj_set_height(s_anime, bottom - top);
            lv_obj_align(s_anime, LV_ALIGN_TOP_MID, 0, top);
        }
        show(s_tongue, bottom - top > 70);
        lv_obj_set_style_translate_y(s_face, lvl ? (int)lv_rand(0, lvl / 6) - lvl / 12 : 0, 0);
    } else if (talking) {
        float w, h, teeth;
        bool tongue = false;
        if (vis) {   // Rhubarb shape, eased
            const viseme_t *v = &VISEME[vis == 'X' || vis < 'A' || vis > 'H' ? 8 : vis - 'A'];
            s_mw += (v->w - s_mw) * VISEME_EASE;
            s_mh += (v->h - s_mh) * VISEME_EASE;
            s_mt += (v->teeth - s_mt) * VISEME_EASE;
            w = s_mw; h = s_mh; teeth = s_mt; tongue = v->tongue;
            // Rhubarb often says B (teeth) or X through a long, loud vowel ("Hell nooo"), so the mouth
            // stays shut and only opens at the end. For those shapes the loudness may open it further.
            // A (lips pressed: M B P, a "Mhm") stays shut however loud.
            if (vis == 'B' || vis == 'G' || vis == 'X') {
                float lh = TALK_MIN_H + (TALK_MAX_H - TALK_MIN_H) * lvl / 100 * LOUD_OPEN;
                if (lh > h) h = lh;
            }
        } else {     // loudness: instant, as before
            w = s_mw = TALK_W;
            h = s_mh = TALK_MIN_H + (TALK_MAX_H - TALK_MIN_H) * lvl / 100;
            teeth = s_mt = 0;
        }
        int wi = (int)(w + 0.5f), hi = (int)(h + 0.5f), ti = (int)(teeth + 0.5f);
        if (lv_obj_get_width(s_talk) != wi || lv_obj_get_height(s_talk) != hi) lv_obj_set_size(s_talk, wi, hi);
        show(s_teeth, ti > 1);
        if (ti > 1) lv_obj_set_size(s_teeth, wi, ti);
        show(s_talk_tongue, tongue);
        if (tongue) lv_obj_set_width(s_talk_tongue, wi * 6 / 10);
    }

    // expression
    pose_t p = { 0 };
    if (s_expr != EXPR_NONE) {
        uint32_t t = now - s_expr_start;
        if (t >= s_expr_ms) s_expr = EXPR_NONE;
        else expr_pose(s_expr, t, s_expr_ms, envelope(t, s_expr_ms), &p);
    }
    if (s_expr == EXPR_NONE) s_expr_spoke = false;
    else if (talking) s_expr_spoke = true;
    if (p.mouth == MOUTH_O && s_expr_spoke) p.mouth = MOUTH_MOOD;   // an "o" right after a line looks like a stray vowel
    if (p.mouth != s_mouth) { s_mouth = p.mouth; remouth = true; }
    if (remouth) show_mouths();
    lv_obj_set_style_translate_x(s_flat, p.mouth_dx, 0);

    // blink: 0 = open, 1 = shut
    if (now >= s_next_blink) { s_blink_at = now; s_next_blink = now + lv_rand(2000, 5000); }
    uint32_t bt = now - s_blink_at;
    float blink = bt < BLINK_CLOSE_MS ? (float)bt / BLINK_CLOSE_MS
                : bt < BLINK_CLOSE_MS + BLINK_OPEN_MS ? 1 - (float)(bt - BLINK_CLOSE_MS) / BLINK_OPEN_MS : 0;

    // eyes + lids
    int lift = -EYES_PEAK_LIFT * open / 100;
    int ew = EYE_W + p.eye_w;
    int eh_full = STYLE[s_mood].eye_h + p.eye_h;
    int eh = (int)(eh_full - (eh_full - 4) * blink);
    for (int i = 0; i < 2; i++) {
        int sx = i == 0 ? -1 : 1;
        int cx = 100 + sx * (EYE_DX + p.spread) + p.gx;
        int cy = 100 + EYE_DY + p.gy + lift - sx * p.tilt;
        lv_obj_set_size(s_eye[i], ew, eh);
        lv_obj_set_pos(s_eye[i], cx - ew / 2, cy - eh / 2);
        int lid_h = eh * p.lid / 100;
        show(s_lid[i], lid_h > 0);
        if (lid_h > 0) {
            lv_obj_set_size(s_lid[i], ew + 8, lid_h + 3);
            lv_obj_set_pos(s_lid[i], cx - ew / 2 - 4, cy - eh / 2 - 3);
        }
    }

    // brows
    bool brows = s_mood != MOOD_HAPPY || p.brows;
    for (int i = 0; i < 2; i++) {
        int sx = i == 0 ? -1 : 1;
        show(s_brow[i], brows);
        if (!brows) continue;
        for (int j = 0; j < 2; j++) {
            bool inner = (i == 0) == (j == 1);
            s_brow_pts[i][j].x = BROW[s_mood][i][j].x + sx * p.spread + p.gx / 3;
            s_brow_pts[i][j].y = BROW[s_mood][i][j].y + p.brow_dy + lift - sx * p.tilt
                               + (inner ? p.brow_inner : 0) + (i == 1 ? p.brow_r : 0);
        }
        lv_line_set_points(s_brow[i], s_brow_pts[i], 2);
    }

    lv_obj_align(s_face, LV_ALIGN_CENTER, 0, FACE_Y + p.face_dy);
    overlays_update(now);
}

/* ---------- mood ---------- */

static void apply_mood(mood_t m)
{
    s_mood = m;
    const mood_style_t *st = &STYLE[m];

    lv_obj_set_style_bg_color(lv_screen_active(), lv_color_hex(st->bg), 0);
    for (int i = 0; i < 2; i++) {
        lv_obj_set_style_bg_color(s_lid[i], lv_color_hex(st->bg), 0);   // lids are made of "screen"
        show(s_cheek[i], m == MOOD_HAPPY);
    }

    show_mouths();
    lv_obj_set_height(s_anime, ANIME_MIN_H);
    lv_obj_align(s_anime, LV_ALIGN_TOP_MID, 0, ANIME_TOP);

    // Face motion: calm bob -> faster bob -> trembling -> shaking while yelling.
    lv_anim_delete(s_face, NULL);
    lv_obj_set_style_translate_x(s_face, 0, 0);
    lv_obj_set_style_translate_y(s_face, 0, 0);
    switch (m) {
    case MOOD_HAPPY:   loop_anim(s_face, set_translate_y, 0, -8, 900); break;
    case MOOD_ANNOYED: loop_anim(s_face, set_translate_y, 0, -4, 1400); break;
    case MOOD_ANGRY:   loop_anim(s_face, set_translate_x, -2, 2, 60); break;
    case MOOD_FURIOUS: loop_anim(s_face, set_translate_x, -7, 7, 45); break;
    default: break;
    }
}

/* ---------- public ---------- */

void face_create(void)
{
    lv_obj_t *scr = lv_screen_active();
    lv_obj_set_style_bg_color(scr, lv_color_hex(STYLE[MOOD_HAPPY].bg), 0);
    lv_obj_set_style_bg_opa(scr, LV_OPA_COVER, 0);
    lv_obj_set_scrollable(scr, false);

    // Transparent box that holds the features, so they can bob and shake while the colour stays put.
    s_face = blob(scr, FACE_SIZE, FACE_SIZE, 0, 0);
    lv_obj_set_style_bg_opa(s_face, LV_OPA_TRANSP, 0);
    lv_obj_align(s_face, LV_ALIGN_CENTER, 0, FACE_Y);
    lv_obj_set_overflow_visible(s_face, true);   // the anime mouth, steam and sweat may stick out

    for (int i = 0; i < 2; i++) {
        int sx = i == 0 ? -1 : 1;
        s_cheek[i] = blob(s_face, 26, 14, 0xFF8FA3, LV_RADIUS_CIRCLE);
        lv_obj_set_style_bg_opa(s_cheek[i], LV_OPA_60, 0);
        lv_obj_align(s_cheek[i], LV_ALIGN_CENTER, sx * 64, 18);

        s_eye[i] = blob(s_face, EYE_W, STYLE[MOOD_HAPPY].eye_h, 0x1C1424, LV_RADIUS_CIRCLE);
        lv_obj_t *shine = blob(s_eye[i], 9, 9, 0xFFFFFF, LV_RADIUS_CIRCLE);
        lv_obj_align(shine, LV_ALIGN_TOP_LEFT, 6, 6);
    }
    for (int i = 0; i < 2; i++) {   // after the eyes, so they're drawn on top
        s_lid[i] = blob(s_face, EYE_W, 1, STYLE[MOOD_HAPPY].bg, 0);
        s_brow[i] = ink_line(s_face, 8);
    }

    s_smile = mouth_arc(s_face, 30, 150, 5);     // bottom of a circle
    s_frown = mouth_arc(s_face, 210, 330, 62);   // top of a circle
    s_flat = ink_line(s_face, 8);
    lv_line_set_points(s_flat, FLAT_MOUTH, 2);
    s_smug = arc(s_face, 56, 15, 105, 8, C_INK); // lopsided: only the right half of a smile
    lv_obj_align(s_smug, LV_ALIGN_CENTER, 6, 8);
    s_o = blob(s_face, 20, 24, 0x3A0A12, LV_RADIUS_CIRCLE);   // small "o" of surprise
    lv_obj_set_style_border_width(s_o, 5, 0);
    lv_obj_set_style_border_color(s_o, C_INK, 0);
    lv_obj_align(s_o, LV_ALIGN_TOP_MID, 0, 124);

    // Talking mouth: grows downward from just under the resting-mouth line.
    s_talk = blob(s_face, TALK_W, TALK_MIN_H, 0x3A0A12, LV_RADIUS_CIRCLE);
    lv_obj_align(s_talk, LV_ALIGN_TOP_MID, 0, 120);
    lv_obj_set_style_clip_corner(s_talk, true, 0);   // teeth and tongue follow the round outline
    s_teeth = blob(s_talk, TALK_W, 6, 0xFFFFFF, 0);
    lv_obj_align(s_teeth, LV_ALIGN_TOP_MID, 0, 0);
    s_talk_tongue = blob(s_talk, 28, 16, 0xFF6B81, LV_RADIUS_CIRCLE);
    lv_obj_align(s_talk_tongue, LV_ALIGN_BOTTOM_MID, 0, 6);
    show(s_teeth, false);
    show(s_talk_tongue, false);

    // Anime mouth: a huge dark rectangle with two rows of teeth and a tongue. It may stick out
    // of the face box, down to the screen's bottom edge.
    s_anime = blob(s_face, ANIME_W, ANIME_MIN_H, 0x2A0508, 12);
    lv_obj_set_style_border_width(s_anime, 4, 0);
    lv_obj_set_style_border_color(s_anime, C_INK, 0);
    lv_obj_align(s_anime, LV_ALIGN_TOP_MID, 0, ANIME_TOP);
    s_tongue = blob(s_anime, 96, 44, 0xFF6B81, LV_RADIUS_CIRCLE);
    lv_obj_align(s_tongue, LV_ALIGN_BOTTOM_MID, 0, 18);
    const int teeth = 6, tooth_w = 23, gap = 3;   // LVGL aligns children inside the 4 px border
    const int x0 = (ANIME_W - 2 * 4 - (teeth * tooth_w + (teeth - 1) * gap)) / 2;
    for (int i = 0; i < teeth; i++) {
        lv_obj_t *top = blob(s_anime, tooth_w, 15, 0xFFFFFF, 3);
        lv_obj_align(top, LV_ALIGN_TOP_LEFT, x0 + i * (tooth_w + gap), 3);
        lv_obj_t *bottom = blob(s_anime, tooth_w, 12, 0xFFFFFF, 3);
        lv_obj_align(bottom, LV_ALIGN_BOTTOM_LEFT, x0 + i * (tooth_w + gap), -3);
    }

    // Overlays. Sweat drop: a round drop with a pointed top (three stacked circles) and a shine.
    s_sweat = blob(scr, 18, 30, 0, 0);
    lv_obj_set_style_bg_opa(s_sweat, LV_OPA_TRANSP, 0);
    lv_obj_t *d = blob(s_sweat, 18, 18, 0x8FD3FF, LV_RADIUS_CIRCLE);
    lv_obj_align(d, LV_ALIGN_BOTTOM_MID, 0, 0);
    d = blob(s_sweat, 11, 11, 0x8FD3FF, LV_RADIUS_CIRCLE);
    lv_obj_align(d, LV_ALIGN_BOTTOM_MID, 0, -11);
    d = blob(s_sweat, 5, 6, 0x8FD3FF, LV_RADIUS_CIRCLE);
    lv_obj_align(d, LV_ALIGN_BOTTOM_MID, 0, -19);
    d = blob(s_sweat, 5, 5, 0xFFFFFF, LV_RADIUS_CIRCLE);
    lv_obj_align(d, LV_ALIGN_BOTTOM_LEFT, 4, -5);
    lv_obj_set_style_border_width(s_sweat, 0, 0);

    // Anger vein (the manga cross mark): four quarter-circles whose bulges meet in the middle.
    s_vein = blob(scr, VEIN_BOX, VEIN_BOX, 0, 0);   // room for the arcs at their biggest throb
    lv_obj_set_style_bg_opa(s_vein, LV_OPA_TRANSP, 0);
    static const int quarter[4][2] = { {0, 90}, {90, 180}, {270, 360}, {180, 270} };   // TL, TR, BL, BR
    for (int i = 0; i < 4; i++) s_vein_arc[i] = arc(s_vein, 16, quarter[i][0], quarter[i][1], 4, lv_color_hex(0xC8102E));

    for (int i = 0; i < 6; i++) s_steam[i] = blob(scr, 12, 12, 0xFFFFFF, LV_RADIUS_CIRCLE);

    show(s_sweat, false);
    show(s_vein, false);
    for (int i = 0; i < 6; i++) show(s_steam[i], false);

    s_next_blink = lv_tick_get() + 3000;
    lv_timer_create(frame_cb, 33, NULL);
    apply_mood(MOOD_HAPPY);
}

void face_set_voice_level(int level)
{
    s_voice = level < 0 ? 0 : level > 100 ? 100 : level;
}

void face_set_viseme(char shape)
{
    s_viseme = shape;
}

void face_set_mood(mood_t mood)
{
    if (mood >= MOOD_COUNT) return;
    if (lvgl_port_lock(0)) {
        apply_mood(mood);
        lvgl_port_unlock();
    }
}

void face_express(expr_t e, int ms)
{
    if (e <= EXPR_NONE || e >= EXPR_COUNT) return;
    if (ms <= 0) ms = 2000;
    if (lvgl_port_lock(0)) {
        uint32_t now = lv_tick_get();
        if (e >= EXPR_SWEAT) {
            s_overlay = e;
            s_ovl_start = now;
            s_ovl_ms = ms;
        } else {
            s_expr = e;
            s_expr_start = now;
            s_expr_ms = ms;
            s_expr_spoke = s_talking;
            s_sign = lv_rand(0, 1) ? 1 : -1;
        }
        lvgl_port_unlock();
    }
}
