// Light patterns for a two-half (back-to-back) LED string. See patterns.c.
#ifndef PATTERNS_H
#define PATTERNS_H
#include <stdint.h>

// Same numbers as P.* in sim/index.html.
enum {
    P_STEADY, P_DIM, P_CROSSFADE, P_BREATHE, P_SLOWFADE, P_WAVES, P_SLOWALT, P_FLICKER, P_TWINKLE,
    P_FASTX, P_ALTERNATE, P_SEQ, P_CHASE, P_ACCEL, P_FLASH, P_HEART, P_SPARKLE, P_AONLY, P_BONLY,
    P_COMBO, P_COUNT
};

extern uint8_t pat_a, pat_b;            // result of the last step: how bright each half looks, 0..255

void eng_select(void);                  // call when the mode changes
// One 10 ms step of `mode`. list/n = the modes on the button (used by P_COMBO).
void eng_step(uint8_t mode, const uint8_t *list, uint8_t n);

#endif
