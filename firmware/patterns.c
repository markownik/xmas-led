// Pattern engine: a line-for-line port of the <script id="engine"> block in sim/index.html.
// Integer maths only, one step = 10 ms. test/compare.sh checks the two give identical output,
// so change them together.
#include "patterns.h"
#include "cos_table.h"

#define COMBO_TICKS 1200                // 12 s per mode in "combination"

struct grp { uint8_t l, t, c; };        // per half: level, target, counter/speed

static struct grp g[2];
static uint16_t ph, subT;
static uint16_t rng = 0xACE1;
static uint8_t iv, ca, cb, sub;
uint8_t pat_a, pat_b;

static void eng_reset(void)             // restart the running pattern (the random generator keeps going)
{
    ph = 0; iv = 0; ca = 0; cb = 0;
    for (uint8_t i = 0; i < 2; i++) { g[i].l = 0; g[i].t = 0; g[i].c = 0; }
}

static uint8_t rnd(void)                // 16-bit xorshift, returns 0..255
{
    uint16_t x = rng;
    x ^= (uint16_t)(x << 7); x ^= x >> 9; x ^= (uint16_t)(x << 8);
    rng = x;
    return (uint8_t)x;
}

static uint8_t flicker_step(struct grp *q)      // wander towards a random level at a random speed
{
    if (q->l == q->t) {
        q->t = (uint8_t)(110 + (((uint16_t)rnd() * 145) >> 8));
        q->c = (uint8_t)(2 + (rnd() & 7));
    }
    if (q->l < q->t) q->l = (q->t - q->l > q->c) ? (uint8_t)(q->l + q->c) : q->t;
    else             q->l = (q->l - q->t > q->c) ? (uint8_t)(q->l - q->c) : q->t;
    return q->l;
}

static uint8_t twinkle_step(struct grp *q)      // full on, with a 250 ms dip now and then
{
    uint8_t v = 255;
    if (q->c == 0) { if (rnd() < 4) q->c = 25; }
    if (q->c > 0) { v = (uint8_t)(255 - (((uint16_t)COS[(uint8_t)(q->c * 10)] * 200) >> 8)); q->c--; }
    return v;
}

static uint8_t sparkle_step(struct grp *q)      // random flash, then decay towards a faint glow
{
    if (rnd() < 8) q->l = 255;
    else { q->l -= q->l >> 2; if (q->l < 8) q->l = 8; }
    return q->l;
}

static void pat(uint8_t m)
{
    uint8_t a = 0, b = 0, p;
    uint16_t v;
    switch (m) {
    case P_STEADY: a = 255; b = 255; break;
    case P_DIM:    a = 110; b = 110; break;
    case P_CROSSFADE:
        a = COS[ph >> 8]; b = 255 - a; ph += 109; break;                        // 6.0 s
    case P_FASTX:
        a = COS[ph >> 8]; b = 255 - a; ph += 437; break;                        // 1.5 s
    case P_BREATHE:
        v = 60 + (((uint16_t)COS[ph >> 8] * 195) >> 8); a = (uint8_t)v; b = (uint8_t)v;
        ph += 131; break;                                                       // 5.0 s
    case P_SLOWFADE:
        v = COS[ph >> 8]; v += v >> 1; if (v > 255) v = 255; a = (uint8_t)v; b = (uint8_t)v;
        ph += 94; break;                                                        // 7.0 s
    case P_WAVES:
        p = ph >> 8; a = COS[p]; b = COS[(uint8_t)(p + 192)];
        ph += 187; break;                                                       // 3.5 s
    case P_SLOWALT:
        p = ph >> 8;
        if (p < 128) a = COS[(uint8_t)(p << 1)]; else b = COS[(uint8_t)((p - 128) << 1)];
        ph += 82; break;                                                        // 8.0 s
    case P_FLICKER: a = flicker_step(&g[0]); b = flicker_step(&g[1]); break;
    case P_TWINKLE: a = twinkle_step(&g[0]); b = twinkle_step(&g[1]); break;
    case P_SPARKLE: a = sparkle_step(&g[0]); b = sparkle_step(&g[1]); break;
    case P_ALTERNATE:
        a = ca ? 0 : 255; b = 255 - a;
        if (++iv >= 50) { iv = 0; ca ^= 1; } break;
    case P_SEQ:
        a = (ca < 2) ? 255 : 0; b = (ca == 1 || ca == 2) ? 255 : 0;
        if (++iv >= 40) { iv = 0; ca = (ca + 1) & 3; } break;
    case P_CHASE:
        v = (ca & 1) ? 0 : 255;
        if (ca < 6) a = (uint8_t)v; else b = (uint8_t)v;
        if (++iv >= 8) { iv = 0; if (++ca >= 12) ca = 0; } break;
    case P_ACCEL:
        if (cb == 0) cb = 60;
        a = ca ? 0 : 255; b = 255 - a;
        if (++iv >= cb) {
            iv = 0; ca ^= 1;
            cb = cb - (cb >> 3) - 1; if (cb < 5) cb = 60;
        } break;
    case P_FLASH:
        v = ca ? 0 : 255; a = (uint8_t)v; b = (uint8_t)v;
        if (++iv >= 25) { iv = 0; ca ^= 1; } break;
    case P_HEART:
        v = 16;
        if (iv < 12) v = 16 + (((uint16_t)COS[(uint8_t)(iv * 21)] * 239) >> 8);
        else if (iv >= 20 && iv < 32) v = 16 + (((uint16_t)COS[(uint8_t)((iv - 20) * 21)] * 239) >> 8);
        a = (uint8_t)v; b = (uint8_t)v;
        if (++iv >= 120) iv = 0;
        break;
    case P_AONLY: a = 255; break;
    case P_BONLY: b = 255; break;
    }
    pat_a = a; pat_b = b;
}

void eng_step(uint8_t m, const uint8_t *list, uint8_t n)
{
    if (m != P_COMBO) { pat(m); return; }
    if (subT == 0) {
        uint8_t k = 0;
        while (k < n && list[sub] == P_COMBO) { if (++sub >= n) sub = 0; k++; }
        eng_reset();
    }
    pat(list[sub] == P_COMBO ? P_STEADY : list[sub]);
    if (++subT >= COMBO_TICKS) { subT = 0; if (++sub >= n) sub = 0; }
}

void eng_select(void) { eng_reset(); sub = 0; subT = 0; }
