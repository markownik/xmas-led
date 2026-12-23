// Christmas light driver for a two-wire string whose halves are wired back to back.
// ATtiny402, internal oscillator, powered from USB 5 V.
//
//   pin 4  PA1  TCA0 WO1            -> gates of half-bridge B (high = that output low)
//   pin 5  PA2  TCA0 WO2, inverted  -> gates of half-bridge A
//   pin 2  PA6  AIN6                <- bridge supply after the 0.5 ohm resistor (current sense)
//   pin 3  PA7  button to GND, internal pull-up
//   pin 6  PA0  UPDI programming
//
// One timer frame is 1 ms. Half A may conduct in the first 0.5 ms, half B in the second, so the
// two never overlap and each LED is lit at most half the time. Both bridge inputs low or both high
// means "off", so no combination of pin states can short the supply.
#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/atomic.h>
#include "patterns.h"

// The modes on the button, in order. Names are in patterns.h; try them in sim/index.html.
static const uint8_t MODES[] = {
    P_STEADY, P_CROSSFADE, P_BREATHE, P_WAVES, P_SLOWALT, P_TWINKLE, P_ALTERNATE, P_CHASE, P_FLASH, P_COMBO,
};
#define N_MODES ((uint8_t)sizeof MODES)

#define PERIOD      10000u      // timer counts per frame at 10 MHz: 1 ms
#define HALF        5000u       // counts each half owns
#define GAMMA_K     5040u       // pulse = level^2 * GAMMA_K / 65536, so 255 -> HALF. Lower it to cap brightness.

// Over-current cut-out. The ADC reads the bridge supply as a fraction of VDD; 0.5 ohm in series
// makes it sag 0.5 V per amp. Below OC_LIMIT (about 1.5 A at 5 V) for OC_COUNT samples in a row,
// the outputs switch off and try again after OC_RETRY.
#define OC_LIMIT    877u
#define OC_COUNT    3
#define OC_RETRY    100         // x 10 ms
#define SAMPLE_MIN  250u        // pulses shorter than 25 us are not sampled
#define SAMPLE_BACK 100u        // sample 10 us before the pulse ends

#define SAVE_DELAY  300         // x 10 ms: remember a new mode once it has stayed for 3 s

#define PWM_OFF     TCA_SINGLE_WGMODE_SINGLESLOPE_gc
#define PWM_ON      (TCA_SINGLE_WGMODE_SINGLESLOPE_gc | TCA_SINGLE_CMP1EN_bm | TCA_SINGLE_CMP2EN_bm)

static volatile uint16_t duty_a, duty_b;        // pulse lengths in timer counts
static volatile uint8_t tick, fault;
static uint8_t slot, frames, over;

// Fires twice a frame, 10 us before the end of each half's pulse, to measure the current there.
ISR(TCA0_CMP0_vect)
{
    TCA0.SINGLE.INTFLAGS = TCA_SINGLE_CMP0_bm;
    if (slot == 0) {
        if (duty_a >= SAMPLE_MIN) ADC0.COMMAND = ADC_STCONV_bm;
        TCA0.SINGLE.CMP0 = PERIOD - SAMPLE_BACK;
        slot = 1;
    } else {
        if (duty_b >= SAMPLE_MIN) ADC0.COMMAND = ADC_STCONV_bm;
        TCA0.SINGLE.CMP0 = duty_a >= SAMPLE_MIN ? duty_a - SAMPLE_BACK : HALF / 2;
        slot = 0;
        if (++frames >= 10) { frames = 0; tick = 1; }
    }
}

ISR(ADC0_RESRDY_vect)
{
    if (ADC0.RES < OC_LIMIT) {                  // reading the result clears the interrupt flag
        if (++over >= OC_COUNT) { TCA0.SINGLE.CTRLB = PWM_OFF; fault = 1; over = 0; }
    } else {
        over = 0;
    }
}

static void set_levels(uint8_t a, uint8_t b)
{
    uint16_t da = (uint16_t)(((uint32_t)((uint16_t)a * a) * GAMMA_K) >> 16);
    uint16_t db = (uint16_t)(((uint32_t)((uint16_t)b * b) * GAMMA_K) >> 16);
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {         // the interrupts use the timer's 16-bit registers too
        duty_a = da;
        duty_b = db;
        TCA0.SINGLE.CMP1BUF = da;                           // half A conducts from count 0 to da
        TCA0.SINGLE.CMP2BUF = db ? PERIOD - db : 0xFFFF;    // half B from PERIOD - db to the end
    }
}

static void save_mode(uint8_t m)
{
    while (NVMCTRL.STATUS & NVMCTRL_EEBUSY_bm) ;
    *(volatile uint8_t *)EEPROM_START = m;      // lands in the page buffer
    _PROTECTED_WRITE_SPM(NVMCTRL.CTRLA, NVMCTRL_CMD_PAGEERASEWRITE_gc);
}

int main(void)
{
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB, CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm);   // 20 MHz / 2

    PORTA.PIN3CTRL = PORT_PULLUPEN_bm;          // unused pin
    PORTA.PIN7CTRL = PORT_PULLUPEN_bm;          // button
    PORTA.PIN6CTRL = PORT_ISC_INPUT_DISABLE_gc; // analogue input

    // Bridge inputs: both low = off. PA2 is inverted at the pin, so its port bit is 1 for low.
    PORTA.PIN2CTRL = PORT_INVEN_bm;
    PORTA.OUTCLR = PIN1_bm;
    PORTA.OUTSET = PIN2_bm;
    PORTA.DIRSET = PIN1_bm | PIN2_bm;

    ADC0.CTRLC = ADC_SAMPCAP_bm | ADC_REFSEL_VDDREF_gc | ADC_PRESC_DIV8_gc;     // 1.25 MHz
    ADC0.CALIB = ADC_DUTYCYC_DUTY25_gc;
    ADC0.MUXPOS = ADC_MUXPOS_AIN6_gc;
    ADC0.INTCTRL = ADC_RESRDY_bm;
    ADC0.CTRLA = ADC_ENABLE_bm;

    TCA0.SINGLE.PER = PERIOD - 1;
    TCA0.SINGLE.CMP0 = HALF / 2;
    TCA0.SINGLE.CMP1 = 0;                       // half A off
    TCA0.SINGLE.CMP2 = 0xFFFF;                  // half B off (never matches)
    TCA0.SINGLE.INTCTRL = TCA_SINGLE_CMP0_bm;
    TCA0.SINGLE.CTRLB = PWM_OFF;
    TCA0.SINGLE.CTRLA = TCA_SINGLE_CLKSEL_DIV1_gc | TCA_SINGLE_ENABLE_bm;

    uint8_t mode = *(volatile uint8_t *)EEPROM_START;
    if (mode >= N_MODES) mode = 0;
    uint8_t saved = mode, button = 0, retry = 0;
    uint16_t save_in = 0;
    eng_select();
    sei();

    for (;;) {
        while (!tick) ;                         // every 10 ms
        tick = 0;

        if (!(TCA0.SINGLE.CTRLB & TCA_SINGLE_CMP1EN_bm)) {      // outputs are off: start-up or cut-out
            if (!fault) TCA0.SINGLE.CTRLB = PWM_ON;
            else if (++retry >= OC_RETRY) { retry = 0; fault = 0; }
        }

        button = (uint8_t)(button << 1) | !(PORTA.IN & PIN7_bm);
        if ((button & 0x0F) == 0x07) {          // pressed for 30 ms after being released
            if (++mode >= N_MODES) mode = 0;
            eng_select();
            save_in = SAVE_DELAY;
        }
        if (save_in && --save_in == 0 && mode != saved) { save_mode(mode); saved = mode; }

        eng_step(MODES[mode], MODES, N_MODES);
        set_levels(pat_a, pat_b);
    }
}
