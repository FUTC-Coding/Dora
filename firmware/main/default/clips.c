// Made by tools/make_clips.py from voice/lines.tsv and voice/cues.tsv. Do not edit.
#include <string.h>
#include "clips.h"

extern const uint8_t happy3_start[] asm("_binary_happy3_pcm_start");
extern const uint8_t happy3_end[] asm("_binary_happy3_pcm_end");
extern const uint8_t threat1_start[] asm("_binary_threat1_pcm_start");
extern const uint8_t threat1_end[] asm("_binary_threat1_pcm_end");
extern const uint8_t annoyed1_start[] asm("_binary_annoyed1_pcm_start");
extern const uint8_t annoyed1_end[] asm("_binary_annoyed1_pcm_end");
extern const uint8_t annoyed2_start[] asm("_binary_annoyed2_pcm_start");
extern const uint8_t annoyed2_end[] asm("_binary_annoyed2_pcm_end");
extern const uint8_t annoyed3_start[] asm("_binary_annoyed3_pcm_start");
extern const uint8_t annoyed3_end[] asm("_binary_annoyed3_pcm_end");
extern const uint8_t annoyed4_start[] asm("_binary_annoyed4_pcm_start");
extern const uint8_t annoyed4_end[] asm("_binary_annoyed4_pcm_end");
extern const uint8_t annoyed5_start[] asm("_binary_annoyed5_pcm_start");
extern const uint8_t annoyed5_end[] asm("_binary_annoyed5_pcm_end");
extern const uint8_t annoyed6_start[] asm("_binary_annoyed6_pcm_start");
extern const uint8_t annoyed6_end[] asm("_binary_annoyed6_pcm_end");
extern const uint8_t annoyed7_start[] asm("_binary_annoyed7_pcm_start");
extern const uint8_t annoyed7_end[] asm("_binary_annoyed7_pcm_end");
extern const uint8_t angry5_start[] asm("_binary_angry5_pcm_start");
extern const uint8_t angry5_end[] asm("_binary_angry5_pcm_end");
extern const uint8_t angry6_start[] asm("_binary_angry6_pcm_start");
extern const uint8_t angry6_end[] asm("_binary_angry6_pcm_end");
extern const uint8_t yell1_start[] asm("_binary_yell1_pcm_start");
extern const uint8_t yell1_end[] asm("_binary_yell1_pcm_end");
extern const uint8_t yell3_start[] asm("_binary_yell3_pcm_start");
extern const uint8_t yell3_end[] asm("_binary_yell3_pcm_end");
extern const uint8_t yell10_start[] asm("_binary_yell10_pcm_start");
extern const uint8_t yell10_end[] asm("_binary_yell10_pcm_end");
extern const uint8_t yell11_start[] asm("_binary_yell11_pcm_start");
extern const uint8_t yell11_end[] asm("_binary_yell11_pcm_end");
extern const uint8_t stopped1_start[] asm("_binary_stopped1_pcm_start");
extern const uint8_t stopped1_end[] asm("_binary_stopped1_pcm_end");
extern const uint8_t rant3_start[] asm("_binary_rant3_pcm_start");
extern const uint8_t rant3_end[] asm("_binary_rant3_pcm_end");
extern const uint8_t rant5_start[] asm("_binary_rant5_pcm_start");
extern const uint8_t rant5_end[] asm("_binary_rant5_pcm_end");
extern const uint8_t boot_start[] asm("_binary_boot_pcm_start");
extern const uint8_t boot_end[] asm("_binary_boot_pcm_end");
extern const uint8_t reopen1_start[] asm("_binary_reopen1_pcm_start");
extern const uint8_t reopen1_end[] asm("_binary_reopen1_pcm_end");
extern const uint8_t reopen2_start[] asm("_binary_reopen2_pcm_start");
extern const uint8_t reopen2_end[] asm("_binary_reopen2_pcm_end");
extern const uint8_t morning_start[] asm("_binary_morning_pcm_start");
extern const uint8_t morning_end[] asm("_binary_morning_pcm_end");
extern const uint8_t latenight_start[] asm("_binary_latenight_pcm_start");
extern const uint8_t latenight_end[] asm("_binary_latenight_pcm_end");
extern const uint8_t tiktok_start[] asm("_binary_tiktok_pcm_start");
extern const uint8_t tiktok_end[] asm("_binary_tiktok_pcm_end");
extern const uint8_t longscroll_start[] asm("_binary_longscroll_pcm_start");
extern const uint8_t longscroll_end[] asm("_binary_longscroll_pcm_end");
extern const uint8_t stopped2_start[] asm("_binary_stopped2_pcm_start");
extern const uint8_t stopped2_end[] asm("_binary_stopped2_pcm_end");
extern const uint8_t stopped3_start[] asm("_binary_stopped3_pcm_start");
extern const uint8_t stopped3_end[] asm("_binary_stopped3_pcm_end");
extern const uint8_t stopped4_start[] asm("_binary_stopped4_pcm_start");
extern const uint8_t stopped4_end[] asm("_binary_stopped4_pcm_end");
extern const uint8_t open_start[] asm("_binary_open_pcm_start");
extern const uint8_t open_end[] asm("_binary_open_pcm_end");
extern const uint8_t open2_start[] asm("_binary_open2_pcm_start");
extern const uint8_t open2_end[] asm("_binary_open2_pcm_end");
extern const uint8_t open3_start[] asm("_binary_open3_pcm_start");
extern const uint8_t open3_end[] asm("_binary_open3_pcm_end");
extern const uint8_t yell18_start[] asm("_binary_yell18_pcm_start");
extern const uint8_t yell18_end[] asm("_binary_yell18_pcm_end");
extern const uint8_t rant7_start[] asm("_binary_rant7_pcm_start");
extern const uint8_t rant7_end[] asm("_binary_rant7_pcm_end");
extern const uint8_t rant8_start[] asm("_binary_rant8_pcm_start");
extern const uint8_t rant8_end[] asm("_binary_rant8_pcm_end");

static const cue_t happy3_cues[] = {
    {     0,  900, CUE_EXPR, EXPR_TILT },
    {   634,  928, CUE_EXPR, EXPR_WIDE },
};
static const mouth_cue_t happy3_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   210, 'E' },
    {   350, 'C' },
    {   490, 'F' },
    {   630, 'E' },
    {   840, 'F' },
    {   910, 'B' },
    {  1120, 'X' },
};
static const cue_t threat1_cues[] = {
    {     0, 1969, CUE_EXPR, EXPR_SQUINT },
    {  1969,  991, CUE_EXPR, EXPR_LEAN },
    {  1969, 2500, CUE_EXPR, EXPR_VEIN },
};
static const mouth_cue_t threat1_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {    70, 'G' },
    {   110, 'C' },
    {   180, 'B' },
    {   320, 'C' },
    {   740, 'B' },
    {  1110, 'C' },
    {  1170, 'B' },
    {  1230, 'F' },
    {  1300, 'B' },
    {  1440, 'C' },
    {  1580, 'B' },
    {  1720, 'C' },
    {  1860, 'F' },
    {  1930, 'A' },
    {  2010, 'B' },
    {  2090, 'F' },
    {  2300, 'C' },
    {  2370, 'A' },
    {  2510, 'X' },
};
static const cue_t annoyed1_cues[] = {
    {     0,  894, CUE_EXPR, EXPR_SIDEEYE },
    {   894,  870, CUE_EXPR, EXPR_LEAN },
};
static const mouth_cue_t annoyed1_mouth[] = {
    {     0, 'X' },
    {    30, 'F' },
    {   290, 'X' },
    {   340, 'D' },
    {   410, 'F' },
    {   610, 'D' },
    {   680, 'B' },
    {  1100, 'C' },
    {  1240, 'A' },
    {  1320, 'X' },
};
static const cue_t annoyed2_cues[] = {
    {     0, 2036, CUE_EXPR, EXPR_SIGH },
    {  2036,  933, CUE_EXPR, EXPR_SIDEEYE },
};
static const mouth_cue_t annoyed2_mouth[] = {
    {     0, 'X' },
    {    10, 'A' },
    {    60, 'X' },
    {    70, 'C' },
    {   130, 'A' },
    {   220, 'D' },
    {   340, 'C' },
    {   390, 'A' },
    {   470, 'F' },
    {   510, 'B' },
    {   760, 'C' },
    {   830, 'B' },
    {  1210, 'C' },
    {  1260, 'B' },
    {  1310, 'F' },
    {  1450, 'A' },
    {  1530, 'B' },
    {  1600, 'C' },
    {  1740, 'A' },
    {  1820, 'C' },
    {  2030, 'B' },
    {  2100, 'C' },
    {  2240, 'H' },
    {  2310, 'B' },
    {  2380, 'E' },
    {  2520, 'X' },
};
static const cue_t annoyed3_cues[] = {
    {     0,  845, CUE_EXPR, EXPR_SQUINT },
    {   845,  611, CUE_EXPR, EXPR_LEAN },
};
static const mouth_cue_t annoyed3_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {   100, 'B' },
    {   590, 'F' },
    {   800, 'C' },
    {   870, 'E' },
    {   940, 'F' },
    {  1010, 'X' },
};
static const cue_t annoyed4_cues[] = {
    {     0,  600, CUE_EXPR, EXPR_WIDE },
    {   363, 1135, CUE_EXPR, EXPR_EYEROLL },
    {  1499, 1127, CUE_EXPR, EXPR_SIDEEYE },
};
static const mouth_cue_t annoyed4_mouth[] = {
    {     0, 'X' },
    {    30, 'F' },
    {    90, 'C' },
    {   210, 'E' },
    {   350, 'C' },
    {   700, 'B' },
    {   770, 'X' },
    {   990, 'B' },
    {  1420, 'A' },
    {  1510, 'B' },
    {  1570, 'E' },
    {  1760, 'B' },
    {  1900, 'C' },
    {  2180, 'X' },
};
static const cue_t annoyed5_cues[] = {
    {     0, 1089, CUE_EXPR, EXPR_SMUG },
    {  1089, 1043, CUE_EXPR, EXPR_EYEROLL },
};
static const mouth_cue_t annoyed5_mouth[] = {
    {     0, 'X' },
    {    10, 'A' },
    {    60, 'D' },
    {   110, 'B' },
    {   360, 'C' },
    {   430, 'E' },
    {   500, 'A' },
    {   580, 'E' },
    {   680, 'B' },
    {  1030, 'E' },
    {  1100, 'A' },
    {  1230, 'B' },
    {  1290, 'C' },
    {  1340, 'B' },
    {  1480, 'F' },
    {  1690, 'X' },
};
static const cue_t annoyed6_cues[] = {
    {     0, 1960, CUE_EXPR, EXPR_SIDEEYE },
    {  1960, 1031, CUE_EXPR, EXPR_EYEROLL },
    {  2991,  709, CUE_EXPR, EXPR_SMUG },
};
static const mouth_cue_t annoyed6_mouth[] = {
    {     0, 'X' },
    {    10, 'A' },
    {    60, 'D' },
    {   130, 'B' },
    {   330, 'C' },
    {   400, 'E' },
    {   470, 'A' },
    {   550, 'E' },
    {   810, 'C' },
    {   880, 'X' },
    {  1110, 'B' },
    {  1150, 'A' },
    {  1230, 'C' },
    {  1320, 'F' },
    {  1460, 'A' },
    {  1540, 'C' },
    {  1690, 'B' },
    {  1830, 'F' },
    {  1970, 'C' },
    {  2040, 'D' },
    {  2180, 'B' },
    {  2250, 'X' },
    {  2410, 'B' },
    {  2450, 'C' },
    {  2490, 'F' },
    {  2840, 'C' },
    {  2910, 'E' },
    {  3050, 'F' },
    {  3260, 'X' },
};
static const cue_t annoyed7_cues[] = {
    {     0, 1477, CUE_EXPR, EXPR_TILT },
    {  1477,  761, CUE_EXPR, EXPR_SQUINT },
    {  2238,  669, CUE_EXPR, EXPR_LEAN },
};
static const mouth_cue_t annoyed7_mouth[] = {
    {     0, 'X' },
    {    30, 'F' },
    {    90, 'C' },
    {   140, 'E' },
    {   210, 'F' },
    {   280, 'C' },
    {   560, 'A' },
    {   660, 'E' },
    {   840, 'B' },
    {   980, 'F' },
    {  1050, 'C' },
    {  1120, 'B' },
    {  1260, 'A' },
    {  1340, 'B' },
    {  1480, 'C' },
    {  1690, 'G' },
    {  1760, 'E' },
    {  1830, 'B' },
    {  2250, 'C' },
    {  2320, 'B' },
    {  2460, 'X' },
};
static const cue_t angry5_cues[] = {
    {     0, 1663, CUE_EXPR, EXPR_SQUINT },
    {  1663, 1713, CUE_EXPR, EXPR_EYEROLL },
    {  2713, 2500, CUE_EXPR, EXPR_VEIN },
};
static const mouth_cue_t angry5_mouth[] = {
    {     0, 'E' },
    {    70, 'F' },
    {   210, 'B' },
    {   350, 'F' },
    {   490, 'G' },
    {   560, 'B' },
    {   770, 'C' },
    {   910, 'G' },
    {   980, 'C' },
    {  1120, 'B' },
    {  1190, 'C' },
    {  1260, 'B' },
    {  1540, 'G' },
    {  1610, 'F' },
    {  1750, 'E' },
    {  1890, 'B' },
    {  2030, 'E' },
    {  2170, 'B' },
    {  2380, 'C' },
    {  2450, 'A' },
    {  2550, 'B' },
    {  2720, 'C' },
    {  2860, 'B' },
    {  2930, 'X' },
};
static const cue_t angry6_cues[] = {
    {     0, 4000, CUE_EXPR, EXPR_SQUINT },
    {  2638,    0, CUE_MOOD, MOOD_FURIOUS },
    {  2638, 2500, CUE_EXPR, EXPR_VEIN },
    {  3078, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t angry6_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {   230, 'B' },
    {   370, 'C' },
    {   440, 'H' },
    {   510, 'C' },
    {   580, 'B' },
    {  1140, 'G' },
    {  1210, 'B' },
    {  1420, 'A' },
    {  1520, 'B' },
    {  1820, 'E' },
    {  2030, 'F' },
    {  2170, 'B' },
    {  2510, 'D' },
    {  2580, 'F' },
    {  2790, 'C' },
    {  2860, 'E' },
    {  2930, 'F' },
    {  3000, 'B' },
    {  3210, 'G' },
    {  3350, 'F' },
    {  3770, 'B' },
    {  3910, 'X' },
};
static const cue_t yell1_cues[] = {
    {     0, 2500, CUE_EXPR, EXPR_VEIN },
    {   842, 3161, CUE_EXPR, EXPR_LEAN },
    {  3229, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t yell1_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   310, 'C' },
    {   450, 'G' },
    {   520, 'C' },
    {   590, 'B' },
    {   730, 'G' },
    {   800, 'E' },
    {   870, 'C' },
    {   940, 'A' },
    {  1020, 'F' },
    {  1130, 'B' },
    {  1200, 'C' },
    {  1340, 'B' },
    {  1550, 'X' },
    {  1760, 'B' },
    {  1820, 'E' },
    {  1870, 'F' },
    {  1940, 'G' },
    {  2010, 'D' },
    {  2080, 'B' },
    {  2150, 'C' },
    {  2360, 'A' },
    {  2440, 'B' },
    {  2650, 'F' },
    {  2720, 'B' },
    {  2790, 'C' },
    {  2930, 'B' },
    {  3070, 'D' },
    {  3260, 'C' },
    {  3310, 'B' },
    {  3560, 'X' },
};
static const cue_t yell3_cues[] = {
    {     0, 2500, CUE_EXPR, EXPR_VEIN },
    {   338, 1414, CUE_EXPR, EXPR_LEAN },
    {  1014, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t yell3_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {    80, 'F' },
    {   120, 'B' },
    {   260, 'F' },
    {   610, 'C' },
    {   680, 'B' },
    {   750, 'G' },
    {   820, 'C' },
    {   890, 'B' },
    {  1030, 'C' },
    {  1100, 'B' },
    {  1170, 'E' },
    {  1310, 'X' },
};
static const cue_t yell10_cues[] = {
    {     0, 2500, CUE_EXPR, EXPR_VEIN },
    {   908, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t yell10_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   450, 'X' },
    {   590, 'C' },
    {   650, 'B' },
    {   780, 'C' },
    {  1060, 'E' },
    {  1270, 'B' },
    {  1340, 'F' },
    {  1480, 'A' },
    {  1560, 'D' },
    {  1690, 'C' },
    {  1750, 'A' },
    {  1830, 'X' },
};
static const cue_t yell11_cues[] = {
    {     0, 1344, CUE_EXPR, EXPR_LEAN },
    {   567, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t yell11_mouth[] = {
    {     0, 'E' },
    {    90, 'B' },
    {   160, 'C' },
    {   370, 'B' },
    {   580, 'C' },
    {   720, 'B' },
    {   930, 'X' },
};
static const cue_t stopped1_cues[] = {
    {     0, 1035, CUE_EXPR, EXPR_LEAN },
    {  1035, 1199, CUE_EXPR, EXPR_WIDE },
};
static const mouth_cue_t stopped1_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   160, 'F' },
    {   600, 'A' },
    {   680, 'B' },
    {   750, 'C' },
    {   880, 'G' },
    {   950, 'B' },
    {  1230, 'C' },
    {  1300, 'H' },
    {  1370, 'B' },
    {  1440, 'C' },
    {  1580, 'H' },
    {  1650, 'B' },
    {  1790, 'X' },
};
static const cue_t rant3_cues[] = {
    {     0, 2470, CUE_EXPR, EXPR_SIGH },
    {  1758,    0, CUE_MOOD, MOOD_ANGRY },
    {  2470, 2728, CUE_EXPR, EXPR_SQUINT },
    {  4181,    0, CUE_MOOD, MOOD_FURIOUS },
    {  4181, 2500, CUE_EXPR, EXPR_VEIN },
    {  4561, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t rant3_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   110, 'A' },
    {   190, 'F' },
    {   230, 'C' },
    {   340, 'B' },
    {   550, 'C' },
    {   690, 'A' },
    {   770, 'B' },
    {   840, 'C' },
    {  1110, 'B' },
    {  1180, 'E' },
    {  1250, 'G' },
    {  1320, 'E' },
    {  1390, 'F' },
    {  1460, 'C' },
    {  1530, 'A' },
    {  1610, 'E' },
    {  1730, 'A' },
    {  1810, 'C' },
    {  2000, 'B' },
    {  2380, 'F' },
    {  2620, 'D' },
    {  2760, 'F' },
    {  3040, 'C' },
    {  3110, 'F' },
    {  3250, 'E' },
    {  3320, 'H' },
    {  3390, 'D' },
    {  3530, 'B' },
    {  3600, 'G' },
    {  3740, 'X' },
    {  3960, 'B' },
    {  4010, 'C' },
    {  4120, 'B' },
    {  4190, 'C' },
    {  4330, 'B' },
    {  4750, 'X' },
};
static const cue_t rant5_cues[] = {
    {     0, 2293, CUE_EXPR, EXPR_SQUINT },
    {  2293, 2353, CUE_EXPR, EXPR_SIDEEYE },
    {  3058,    0, CUE_MOOD, MOOD_FURIOUS },
    {  3058, 2500, CUE_EXPR, EXPR_VEIN },
    {  3652, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t rant5_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {   100, 'B' },
    {   580, 'A' },
    {   630, 'B' },
    {  1010, 'F' },
    {  1150, 'B' },
    {  1220, 'C' },
    {  1290, 'A' },
    {  1460, 'B' },
    {  1670, 'E' },
    {  1740, 'C' },
    {  1950, 'G' },
    {  2020, 'C' },
    {  2300, 'B' },
    {  2440, 'X' },
    {  2570, 'B' },
    {  2620, 'E' },
    {  2740, 'C' },
    {  3020, 'B' },
    {  3160, 'X' },
    {  3470, 'B' },
    {  3600, 'G' },
    {  3670, 'B' },
    {  3950, 'C' },
    {  4020, 'B' },
    {  4230, 'X' },
};
static const cue_t boot_cues[] = {
    {     0,  700, CUE_EXPR, EXPR_WIDE },
    {  1298, 1003, CUE_EXPR, EXPR_SQUINT },
};
static const mouth_cue_t boot_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {   160, 'B' },
    {   230, 'C' },
    {   300, 'A' },
    {   360, 'B' },
    {   420, 'A' },
    {   470, 'B' },
    {   540, 'E' },
    {   670, 'B' },
    {   740, 'C' },
    {   880, 'X' },
    {  1100, 'B' },
    {  1220, 'A' },
    {  1300, 'F' },
    {  1370, 'D' },
    {  1510, 'B' },
    {  1650, 'F' },
    {  1860, 'X' },
};
static const cue_t reopen1_cues[] = {
    {     0, 2151, CUE_EXPR, EXPR_SQUINT },
    {  2151,  611, CUE_EXPR, EXPR_WIDE },
    {  2151, 2500, CUE_EXPR, EXPR_VEIN },
};
static const mouth_cue_t reopen1_mouth[] = {
    {     0, 'X' },
    {    30, 'E' },
    {   290, 'F' },
    {   360, 'B' },
    {   640, 'G' },
    {   710, 'E' },
    {   780, 'G' },
    {   850, 'B' },
    {  1130, 'C' },
    {  1200, 'B' },
    {  1550, 'X' },
    {  1760, 'B' },
    {  1830, 'F' },
    {  1900, 'A' },
    {  1980, 'C' },
    {  2180, 'B' },
    {  2320, 'X' },
};
static const cue_t reopen2_cues[] = {
    {     0, 1532, CUE_EXPR, EXPR_TILT },
    {  1532, 1121, CUE_EXPR, EXPR_SMUG },
};
static const mouth_cue_t reopen2_mouth[] = {
    {     0, 'F' },
    {   190, 'G' },
    {   260, 'C' },
    {   470, 'B' },
    {   610, 'A' },
    {   690, 'B' },
    {  1200, 'F' },
    {  1260, 'B' },
    {  1450, 'C' },
    {  1660, 'B' },
    {  1810, 'A' },
    {  1860, 'C' },
    {  1940, 'A' },
    {  2020, 'B' },
    {  2210, 'X' },
};
static const cue_t morning_cues[] = {
    {     0, 1674, CUE_EXPR, EXPR_SQUINT },
    {  1674, 1048, CUE_EXPR, EXPR_EYEROLL },
};
static const mouth_cue_t morning_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   160, 'C' },
    {   230, 'B' },
    {   370, 'C' },
    {   440, 'A' },
    {   520, 'B' },
    {   590, 'G' },
    {   660, 'E' },
    {   730, 'A' },
    {   820, 'B' },
    {   880, 'C' },
    {   930, 'B' },
    {  1000, 'G' },
    {  1070, 'C' },
    {  1210, 'B' },
    {  1510, 'A' },
    {  1630, 'E' },
    {  1720, 'F' },
    {  1790, 'B' },
    {  2000, 'E' },
    {  2070, 'B' },
    {  2280, 'X' },
};
static const cue_t latenight_cues[] = {
    {   362, 1208, CUE_EXPR, EXPR_WIDE },
    {  1570,  642, CUE_EXPR, EXPR_LEAN },
};
static const mouth_cue_t latenight_mouth[] = {
    {     0, 'X' },
    {    20, 'B' },
    {   230, 'A' },
    {   310, 'B' },
    {   370, 'C' },
    {   490, 'G' },
    {   560, 'C' },
    {   770, 'B' },
    {  1140, 'E' },
    {  1280, 'F' },
    {  1350, 'B' },
    {  1630, 'A' },
    {  1770, 'X' },
};
static const cue_t tiktok_cues[] = {
    {     0,  600, CUE_EXPR, EXPR_WIDE },
    {   815, 2077, CUE_EXPR, EXPR_SQUINT },
    {  1629, 2500, CUE_EXPR, EXPR_SWEAT },
};
static const mouth_cue_t tiktok_mouth[] = {
    {     0, 'B' },
    {   220, 'D' },
    {   430, 'C' },
    {   500, 'B' },
    {  1060, 'A' },
    {  1140, 'C' },
    {  1220, 'F' },
    {  1360, 'A' },
    {  1460, 'B' },
    {  1520, 'C' },
    {  1580, 'B' },
    {  1790, 'D' },
    {  1860, 'B' },
    {  2140, 'A' },
    {  2220, 'B' },
    {  2450, 'X' },
};
static const cue_t longscroll_cues[] = {
    {     0, 2370, CUE_EXPR, EXPR_SIGH },
    {  1191, 2500, CUE_EXPR, EXPR_SWEAT },
};
static const mouth_cue_t longscroll_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   200, 'A' },
    {   280, 'B' },
    {   340, 'C' },
    {   390, 'B' },
    {   860, 'C' },
    {   910, 'B' },
    {   950, 'C' },
    {  1160, 'B' },
    {  1440, 'G' },
    {  1510, 'F' },
    {  1650, 'B' },
    {  1930, 'X' },
};
static const cue_t stopped2_cues[] = {
    {     0, 1662, CUE_EXPR, EXPR_SIGH },
    {  1662,  732, CUE_EXPR, EXPR_SMUG },
};
static const mouth_cue_t stopped2_mouth[] = {
    {     0, 'X' },
    {    30, 'G' },
    {   130, 'C' },
    {   340, 'B' },
    {   730, 'C' },
    {   950, 'B' },
    {  1020, 'E' },
    {  1440, 'G' },
    {  1510, 'B' },
    {  1720, 'A' },
    {  1800, 'C' },
    {  1950, 'X' },
};
static const cue_t stopped3_cues[] = {
    {     0,  497, CUE_EXPR, EXPR_WIDE },
    {   497,  997, CUE_EXPR, EXPR_TILT },
};
static const mouth_cue_t stopped3_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {   220, 'B' },
    {   290, 'F' },
    {   360, 'A' },
    {   500, 'B' },
    {   630, 'C' },
    {   840, 'E' },
    {   980, 'C' },
    {  1050, 'X' },
};
static const cue_t stopped4_cues[] = {
    {   349, 1047, CUE_EXPR, EXPR_TILT },
};
static const mouth_cue_t stopped4_mouth[] = {
    {     0, 'X' },
    {    10, 'B' },
    {    90, 'A' },
    {   160, 'B' },
    {   240, 'E' },
    {   310, 'A' },
    {   440, 'B' },
    {   490, 'C' },
    {   530, 'B' },
    {   740, 'F' },
    {   950, 'X' },
};
static const cue_t open_cues[] = {
    {   150, 2954, CUE_EXPR, EXPR_SQUINT },
    {  3104, 1001, CUE_EXPR, EXPR_LEAN },
};
static const mouth_cue_t open_mouth[] = {
    {     0, 'X' },
    {    10, 'A' },
    {    60, 'C' },
    {   130, 'B' },
    {   260, 'C' },
    {   400, 'B' },
    {   470, 'E' },
    {   540, 'B' },
    {   750, 'F' },
    {   820, 'C' },
    {   960, 'B' },
    {  1240, 'A' },
    {  1330, 'B' },
    {  1410, 'C' },
    {  1480, 'B' },
    {  1620, 'C' },
    {  1760, 'H' },
    {  1830, 'B' },
    {  1900, 'H' },
    {  1970, 'C' },
    {  2040, 'G' },
    {  2110, 'B' },
    {  2550, 'F' },
    {  2620, 'B' },
    {  2900, 'D' },
    {  3040, 'C' },
    {  3320, 'A' },
    {  3400, 'B' },
    {  3700, 'X' },
};
static const cue_t open2_cues[] = {
    {     0,  771, CUE_EXPR, EXPR_SIDEEYE },
    {   771, 1605, CUE_EXPR, EXPR_SQUINT },
};
static const mouth_cue_t open2_mouth[] = {
    {     0, 'B' },
    {   230, 'D' },
    {   440, 'C' },
    {   510, 'B' },
    {   870, 'A' },
    {   990, 'E' },
    {  1030, 'A' },
    {  1110, 'B' },
    {  1230, 'C' },
    {  1440, 'B' },
    {  1720, 'E' },
    {  1930, 'X' },
};
static const cue_t open3_cues[] = {
    {     0, 1362, CUE_EXPR, EXPR_EYEROLL },
};
static const mouth_cue_t open3_mouth[] = {
    {     0, 'X' },
    {    30, 'B' },
    {   390, 'C' },
    {   460, 'A' },
    {   540, 'C' },
    {   920, 'X' },
};
static const cue_t yell18_cues[] = {
    {     0, 2500, CUE_EXPR, EXPR_VEIN },
    {  1286, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t yell18_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {    80, 'B' },
    {   200, 'F' },
    {   270, 'C' },
    {   340, 'B' },
    {   410, 'D' },
    {   600, 'C' },
    {   650, 'B' },
    {  1070, 'C' },
    {  1130, 'B' },
    {  1400, 'E' },
    {  1470, 'B' },
    {  1610, 'E' },
    {  1680, 'C' },
    {  1750, 'B' },
    {  1820, 'A' },
    {  1900, 'C' },
    {  1960, 'B' },
    {  2090, 'C' },
    {  2230, 'H' },
    {  2300, 'G' },
    {  2370, 'X' },
};
static const cue_t rant7_cues[] = {
    {     0, 4000, CUE_EXPR, EXPR_SIGH },
    {  2520,    0, CUE_MOOD, MOOD_ANGRY },
    {  2520, 2500, CUE_EXPR, EXPR_VEIN },
    {  3581,    0, CUE_MOOD, MOOD_FURIOUS },
    {  4067, 2500, CUE_EXPR, EXPR_STEAM },
};
static const mouth_cue_t rant7_mouth[] = {
    {     0, 'X' },
    {    30, 'F' },
    {   210, 'A' },
    {   290, 'B' },
    {   590, 'A' },
    {   670, 'D' },
    {   750, 'B' },
    {   890, 'G' },
    {   960, 'B' },
    {  1610, 'F' },
    {  1810, 'A' },
    {  1890, 'B' },
    {  1960, 'C' },
    {  2100, 'G' },
    {  2170, 'C' },
    {  2240, 'B' },
    {  2450, 'E' },
    {  2590, 'F' },
    {  2730, 'B' },
    {  2800, 'E' },
    {  3010, 'C' },
    {  3230, 'A' },
    {  3370, 'B' },
    {  3430, 'C' },
    {  3550, 'E' },
    {  3690, 'F' },
    {  3830, 'B' },
    {  3970, 'A' },
    {  4050, 'B' },
    {  4130, 'C' },
    {  4270, 'B' },
    {  4410, 'F' },
    {  4690, 'X' },
};
static const cue_t rant8_cues[] = {
    {     0, 1850, CUE_EXPR, EXPR_SQUINT },
    {  1850,  732, CUE_EXPR, EXPR_LEAN },
};
static const mouth_cue_t rant8_mouth[] = {
    {     0, 'X' },
    {    30, 'C' },
    {   100, 'B' },
    {   440, 'X' },
    {   640, 'B' },
    {   670, 'A' },
    {   750, 'E' },
    {   950, 'B' },
    {  1370, 'C' },
    {  1580, 'A' },
    {  1660, 'B' },
    {  2140, 'X' },
};

const clip_t CLIPS[] = {
    { "happy3", happy3_start, happy3_end, MOOD_HAPPY, happy3_cues, 2, happy3_mouth, 9 },
    { "threat1", threat1_start, threat1_end, MOOD_ANGRY, threat1_cues, 3, threat1_mouth, 21 },
    { "annoyed1", annoyed1_start, annoyed1_end, MOOD_ANNOYED, annoyed1_cues, 2, annoyed1_mouth, 10 },
    { "annoyed2", annoyed2_start, annoyed2_end, MOOD_ANNOYED, annoyed2_cues, 2, annoyed2_mouth, 26 },
    { "annoyed3", annoyed3_start, annoyed3_end, MOOD_ANNOYED, annoyed3_cues, 2, annoyed3_mouth, 8 },
    { "annoyed4", annoyed4_start, annoyed4_end, MOOD_ANNOYED, annoyed4_cues, 3, annoyed4_mouth, 14 },
    { "annoyed5", annoyed5_start, annoyed5_end, MOOD_ANNOYED, annoyed5_cues, 2, annoyed5_mouth, 16 },
    { "annoyed6", annoyed6_start, annoyed6_end, MOOD_ANNOYED, annoyed6_cues, 3, annoyed6_mouth, 29 },
    { "annoyed7", annoyed7_start, annoyed7_end, MOOD_ANNOYED, annoyed7_cues, 3, annoyed7_mouth, 21 },
    { "angry5", angry5_start, angry5_end, MOOD_ANGRY, angry5_cues, 3, angry5_mouth, 24 },
    { "angry6", angry6_start, angry6_end, MOOD_ANGRY, angry6_cues, 4, angry6_mouth, 24 },
    { "yell1", yell1_start, yell1_end, MOOD_FURIOUS, yell1_cues, 3, yell1_mouth, 32 },
    { "yell3", yell3_start, yell3_end, MOOD_FURIOUS, yell3_cues, 3, yell3_mouth, 14 },
    { "yell10", yell10_start, yell10_end, MOOD_FURIOUS, yell10_cues, 2, yell10_mouth, 14 },
    { "yell11", yell11_start, yell11_end, MOOD_FURIOUS, yell11_cues, 2, yell11_mouth, 7 },
    { "stopped1", stopped1_start, stopped1_end, MOOD_HAPPY, stopped1_cues, 2, stopped1_mouth, 15 },
    { "rant3", rant3_start, rant3_end, MOOD_ANNOYED, rant3_cues, 6, rant3_mouth, 38 },
    { "rant5", rant5_start, rant5_end, MOOD_ANGRY, rant5_cues, 5, rant5_mouth, 27 },
    { "boot", boot_start, boot_end, MOOD_HAPPY, boot_cues, 2, boot_mouth, 19 },
    { "reopen1", reopen1_start, reopen1_end, MOOD_ANGRY, reopen1_cues, 3, reopen1_mouth, 17 },
    { "reopen2", reopen2_start, reopen2_end, MOOD_ANNOYED, reopen2_cues, 2, reopen2_mouth, 15 },
    { "morning", morning_start, morning_end, MOOD_ANNOYED, morning_cues, 2, morning_mouth, 23 },
    { "latenight", latenight_start, latenight_end, MOOD_ANGRY, latenight_cues, 2, latenight_mouth, 13 },
    { "tiktok", tiktok_start, tiktok_end, MOOD_ANGRY, tiktok_cues, 3, tiktok_mouth, 16 },
    { "longscroll", longscroll_start, longscroll_end, MOOD_ANNOYED, longscroll_cues, 2, longscroll_mouth, 14 },
    { "stopped2", stopped2_start, stopped2_end, MOOD_HAPPY, stopped2_cues, 2, stopped2_mouth, 12 },
    { "stopped3", stopped3_start, stopped3_end, MOOD_HAPPY, stopped3_cues, 2, stopped3_mouth, 10 },
    { "stopped4", stopped4_start, stopped4_end, MOOD_HAPPY, stopped4_cues, 1, stopped4_mouth, 11 },
    { "open", open_start, open_end, MOOD_ANNOYED, open_cues, 2, open_mouth, 29 },
    { "open2", open2_start, open2_end, MOOD_ANNOYED, open2_cues, 2, open2_mouth, 12 },
    { "open3", open3_start, open3_end, MOOD_ANNOYED, open3_cues, 1, open3_mouth, 6 },
    { "yell18", yell18_start, yell18_end, MOOD_FURIOUS, yell18_cues, 2, yell18_mouth, 23 },
    { "rant7", rant7_start, rant7_end, MOOD_ANNOYED, rant7_cues, 5, rant7_mouth, 33 },
    { "rant8", rant8_start, rant8_end, MOOD_ANGRY, rant8_cues, 2, rant8_mouth, 12 },
};
const int CLIPS_COUNT = sizeof CLIPS / sizeof CLIPS[0];

const clip_t *clip_find(const char *name)
{
    for (int i = 0; i < CLIPS_COUNT; i++)
        if (strcmp(CLIPS[i].name, name) == 0) return &CLIPS[i];
    return NULL;
}
