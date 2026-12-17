#pragma once

#include <stdint.h>

namespace toyo65 {

struct Mark {
    uint8_t column, row, width, height;
};

struct Pattern {
    uint16_t first_tick;
    Mark marks[16];
};

#include "output/framelines/live/positions.inc"

enum class Ink { black, toyo, lomo };

class Reticle {
    const Pattern* visible = nullptr;
    bool initialized = false;

    static const Pattern* select(int32_t tick) {
        if (tick < 0 || tick > last_tick) return nullptr;
        unsigned low = 0;
        unsigned high = sizeof(positions) / sizeof(positions[0]);
        while (low + 1 < high) {
            unsigned mid = (low + high) / 2;
            if (positions[mid].first_tick <= tick) low = mid;
            else high = mid;
        }
        return &positions[low];
    }

public:
    template <class Fill>
    void update(int32_t tick, bool referenced, Fill fill) {
        const Pattern* desired = referenced ? select(tick) : nullptr;
        if (!initialized) {
            fill(0, 0, 240, 240, Ink::black);
            initialized = true;
        }
        if (visible == desired) return;
        if (visible) {
            for (const Mark& mark : visible->marks)
                fill(mark.column, mark.row, mark.width, mark.height, Ink::black);
        }
        if (desired) {
            for (unsigned index = 0; index < 16; ++index) {
                const Mark& mark = desired->marks[index];
                fill(mark.column, mark.row, mark.width, mark.height, index < 8 ? Ink::toyo : Ink::lomo);
            }
        }
        visible = desired;
    }
};

}
