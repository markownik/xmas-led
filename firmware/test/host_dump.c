// Runs patterns.c on the computer and prints "mode tick a b", for comparison with js_dump.js.
#include <stdio.h>
#include "../patterns.h"

int main(void)
{
    static const uint8_t LIST[] = { 0, 2, 19, 12, 19, 7 };
    for (int m = 0; m < P_COUNT; m++) {
        eng_select();
        for (int t = 0; t < 4000; t++) {
            eng_step((uint8_t)m, LIST, sizeof LIST);
            printf("%d %d %d %d\n", m, t, pat_a, pat_b);
        }
    }
    return 0;
}
