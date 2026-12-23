/* STM32F103C8T6, reset clock HSI 8 MHz. */
typedef unsigned int u32;
#define REG(a) (*(volatile u32 *)(a))
#define TIM2(off) REG(0x40000000u + (off))
#define PC13 (1u << 13)
#define HOME 1500u
#define SIDE 1750u
#define STEP 10u

void reset(void);
static void halt(void) { for (;;) {} }
__attribute__((used, section(".vectors")))
const u32 vectors[16] = {
    0x20005000u, (u32)reset, [2 ... 15] = (u32)halt
};

static void setup(void) {
    REG(0x40021018) |= (1u<<14) | (7u<<2);  // USART1, GPIO A/B/C
    REG(0x4002101C) |= 1u;                   // TIM2
    REG(0x40010800) = (REG(0x40010800) & ~15u) | 0xAu;       // PA0 TIM2_CH1
    REG(0x40010804) = (REG(0x40010804) & ~0xF0u) | 0xA0u;   // PA9 TX
    REG(0x40010C10) = 3u << 12;
    REG(0x40010C04) = (REG(0x40010C04) & ~0xFF0000u) | 0x880000u;
    REG(0x40011010) = PC13;
    REG(0x40011004) = (REG(0x40011004) & ~0xF00000u) | 0x200000u;
    REG(0x40013808) = 833;       // 9600 baud
    REG(0x4001380C) = (1u<<13) | (1u<<3);
    TIM2(0x28) = 7;       //PSC
    TIM2(0x2C) = 19999;   //ARR
    TIM2(0x34) = HOME;    //CCR1
    TIM2(0x18) = 0x68;           // PWM1, preload
    TIM2(0x14) = 1;
    TIM2(0x10) = 0;
    TIM2(0x20) = 1;
    TIM2(0x00) = 0x81;
}

void reset(void) {
    setup();
    u32 pulse = HOME, target = HOME, wait = 0, back = 0;
    u32 prev = 0, stable = 0, ticks = 0;
    for (;;) {
        if (!(TIM2(0x10) & 1u)) continue;
        TIM2(0x10) = 0;
        u32 keys = (~REG(0x40010C08) >> 12) & 3u;
        u32 down = 0;
        if (keys == prev) {
            down = keys & ~stable;
            stable = keys;
        }
        prev = keys;
        if (down) {
            target = (target == HOME) ? SIDE : HOME;
            back = (target == SIDE && (down & 2u)) ? 200u : 0;
            wait = 41;
        } else if (pulse != target) {
            pulse = (pulse < target) ? pulse + STEP : pulse - STEP;
            TIM2(0x34) = pulse;
        } else if (wait) {
            // Timed event only; the servo has no position feedback.
            if (--wait == 0) REG(0x40013804) = (target == SIDE) ? 'B' : 'A';
        } else if (back && --back == 0) {
            target = HOME;
            wait = 41;
        }
        ticks = (ticks + 1u) % 50u;
        REG(0x40011010) = (target == SIDE || ticks < 5u) ? PC13 << 16 : PC13;
    }
}
