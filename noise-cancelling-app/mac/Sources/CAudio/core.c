/* What the audio callback does. Start at `aud_process`. Keeps to what is safe there: no allocation, short locks. */
#include "CAudio.h"

#include <math.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>

#define KEPT_SEC 10
#define SLIP_SEC 0.01
#define START_SEC 1.0
#define SAME_SHIFT_SEC 0.001
#define SHIFTED_BLOCKS 4 /* see play/mac_audio.py: one early stamp now and then is not a stall */

typedef struct {
    double hz, amplitude, phase;
} Tone;

typedef struct {
    Tone tones[AUD_MAX_SLOTS];
    double carried[AUD_MAX_SLOTS];
    double balance[AUD_MAX_SLOTS][4]; /* left re, im, right re, im */
} Bank;

struct aud {
    int sample_rate, slots;
    Bank bank, old;
    bool fading;
    int64_t fade_done, fade_length, sample_index;
    double ceiling;
    bool hushed;
    double *ring;
    int64_t ring_size, heard;
    int slips;
    double late_sec; /* how much later the speakers are now heard, summed over the stalls that told */
    int unmeasured;  /* stalls that did not */
    double shift[2];
    bool shifted[2];
    int away[2];
    pthread_mutex_t lock;
};

aud *aud_new(int sample_rate, int slots) {
    if (slots < 1 || slots > AUD_MAX_SLOTS) return NULL;
    aud *a = calloc(1, sizeof *a);
    a->sample_rate = sample_rate;
    a->slots = slots;
    a->ceiling = 1.0;
    for (int i = 0; i < slots; i++) a->bank.balance[i][0] = a->bank.balance[i][2] = 1.0;
    a->ring_size = (int64_t)KEPT_SEC * sample_rate;
    a->ring = calloc((size_t)a->ring_size, sizeof(double));
    pthread_mutexattr_t attributes;
    pthread_mutexattr_init(&attributes);
    pthread_mutexattr_settype(&attributes, PTHREAD_MUTEX_RECURSIVE);
    pthread_mutex_init(&a->lock, &attributes);
    pthread_mutexattr_destroy(&attributes);
    return a;
}

void aud_free(aud *a) {
    if (!a) return;
    pthread_mutex_destroy(&a->lock);
    free(a->ring);
    free(a);
}

/* Adds `weight(n)` of the bank's sines to `out` and moves its phases on. */
static void sines(const aud *a, Bank *bank, double *out, int frames, int64_t done, int64_t length, bool rising) {
    for (int i = 0; i < a->slots; i++) {
        Tone t = bank->tones[i];
        double step = 2.0 * M_PI * t.hz / a->sample_rate;
        const double *b = bank->balance[i];
        for (int n = 0; n < frames && t.amplitude != 0.0; n++) {
            double weight = 1.0;
            if (length) {
                double share = fmin((double)(done + n + 1) / (double)length, 1.0);
                weight = rising ? share : 1.0 - share;
            }
            double angle = t.phase + bank->carried[i] + step * n;
            double re = weight * t.amplitude * cos(angle), im = weight * t.amplitude * sin(angle);
            out[2 * n] += re * b[1] + im * b[0];
            out[2 * n + 1] += re * b[3] + im * b[2];
        }
        bank->carried[i] = fmod(bank->carried[i] + step * frames, 2.0 * M_PI);
    }
}

static void render(aud *a, double *out, int frames) {
    memset(out, 0, sizeof(double) * 2 * (size_t)frames);
    if (a->fading) {
        sines(a, &a->bank, out, frames, a->fade_done, a->fade_length, true);
        sines(a, &a->old, out, frames, a->fade_done, a->fade_length, false);
        a->fade_done += frames;
        a->fading = a->fade_done < a->fade_length;
    } else {
        sines(a, &a->bank, out, frames, 0, 0, true);
    }
    a->sample_index += frames;
    for (int n = 0; n < 2 * frames; n++)
        out[n] = a->hushed ? 0.0 : fmax(-a->ceiling, fmin(a->ceiling, out[n]));
}

/* A stall shows as audio the system says it dropped, or as timestamps that moved and stayed moved. */
static bool slipped(aud *a, double adc, double dac, bool dropped) {
    double jumps[2];
    int jumped = 0;
    double stamps[2] = {adc, dac};
    for (int i = 0; i < 2; i++) {
        if (stamps[i] == 0.0) {
            a->shifted[i] = false;
            a->away[i] = 0;
            continue;
        }
        double late = stamps[i] - (double)a->heard / a->sample_rate;
        if (!a->shifted[i] || fabs(late - a->shift[i]) <= SLIP_SEC) {
            a->shift[i] = late; /* follows the slow drift of the two clocks */
            a->shifted[i] = true;
            a->away[i] = 0;
        } else if (++a->away[i] >= SHIFTED_BLOCKS) {
            jumps[jumped++] = late - a->shift[i];
            a->shift[i] = late;
            a->away[i] = 0;
        }
    }
    if ((double)a->heard < START_SEC * a->sample_rate || !(jumped || dropped)) return false;
    /* Both stamps moving by the same says by how much the speakers have fallen behind the microphone. */
    if (jumped == 2 && fabs(jumps[0] - jumps[1]) <= SAME_SHIFT_SEC && !dropped)
        a->late_sec += (jumps[0] + jumps[1]) / 2;
    else
        a->unmeasured++;
    return true;
}

void aud_process(aud *a, const double *in, double *out, int frames, double adc, double dac, bool dropped) {
    pthread_mutex_lock(&a->lock);
    render(a, out, frames);
    if (slipped(a, adc, dac, dropped)) a->slips++;
    for (int n = 0; n < frames; n++) a->ring[(a->heard + n) % a->ring_size] = in[n];
    a->heard += frames;
    pthread_mutex_unlock(&a->lock);
}

void aud_begin(aud *a) { pthread_mutex_lock(&a->lock); }

void aud_end(aud *a) { pthread_mutex_unlock(&a->lock); }

void aud_glide(aud *a, double seconds) {
    aud_begin(a);
    a->old = a->bank;
    a->fading = true;
    a->fade_done = 0;
    a->fade_length = (int64_t)(seconds * a->sample_rate);
    if (a->fade_length < 1) a->fade_length = 1;
    aud_end(a);
}

double aud_clock_sec(aud *a) {
    aud_begin(a);
    double seconds = (double)a->sample_index / a->sample_rate;
    aud_end(a);
    return seconds;
}

void aud_align(aud *a, int slot, double hz) {
    aud_begin(a);
    a->bank.carried[slot] = fmod(2.0 * M_PI * hz * aud_clock_sec(a), 2.0 * M_PI);
    a->bank.tones[slot].hz = hz;
    aud_end(a);
}

void aud_set_balance(aud *a, int slot, double left_re, double left_im, double right_re, double right_im) {
    aud_begin(a);
    double *b = a->bank.balance[slot];
    b[0] = left_re, b[1] = left_im, b[2] = right_re, b[3] = right_im;
    aud_end(a);
}

void aud_set(aud *a, int slot, double hz, double amplitude, double phase) {
    aud_begin(a);
    a->bank.tones[slot] = (Tone){hz, amplitude, phase};
    aud_end(a);
}

void aud_set_ceiling(aud *a, double ceiling) {
    aud_begin(a);
    a->ceiling = fmax(0.0, fmin(1.0, ceiling));
    aud_end(a);
}

void aud_hush(aud *a) {
    aud_begin(a);
    a->hushed = true;
    aud_end(a);
}

int64_t aud_heard(aud *a) {
    aud_begin(a);
    int64_t heard = a->heard;
    aud_end(a);
    return heard;
}

int64_t aud_recent(aud *a, double *into, int64_t count, int64_t *copied) {
    aud_begin(a);
    int64_t kept = a->heard < a->ring_size ? a->heard : a->ring_size;
    if (count > kept) count = kept;
    int64_t first = a->heard - count;
    for (int64_t n = 0; n < count; n++) into[n] = a->ring[(first + n) % a->ring_size];
    *copied = count;
    aud_end(a);
    return first;
}

int aud_slips(aud *a) {
    aud_begin(a);
    int slips = a->slips;
    aud_end(a);
    return slips;
}

int aud_unmeasured(aud *a) {
    aud_begin(a);
    int unmeasured = a->unmeasured;
    aud_end(a);
    return unmeasured;
}

double aud_late_sec(aud *a) {
    aud_begin(a);
    double late = a->late_sec;
    aud_end(a);
    return late;
}

double aud_loop_delay(aud *a) {
    aud_begin(a);
    double delay = a->shifted[0] && a->shifted[1] ? a->shift[1] - a->shift[0] : -1.0;
    aud_end(a);
    return delay >= 0.005 && delay <= 0.6 ? delay : -1.0;
}

void aud_new_stream(aud *a) {
    aud_begin(a);
    a->shifted[0] = a->shifted[1] = false;
    a->away[0] = a->away[1] = 0;
    aud_end(a);
}
