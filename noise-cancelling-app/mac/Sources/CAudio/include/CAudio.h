/* The app's sound: several tones out of two speakers, the microphone kept in a ring, one sample clock.
 *
 * `core.c` is everything the audio callback does, with no Core Audio in it, so it is tested anywhere.
 * `coreaudio.c` joins the Mac's built-in microphone and speakers and calls it (macOS only).
 * It does what `play/players.py` (ToneSet) and `play/mac_audio.py` (MacAudio) do for the Python tools. */
#ifndef CAUDIO_H
#define CAUDIO_H

#include <stdbool.h>
#include <stdint.h>

#define AUD_MAX_SLOTS 8

typedef struct aud aud;

aud *aud_new(int sample_rate, int slots);
void aud_free(aud *a);

/* The callback. `in` is the microphone (mono), `out` gets `frames` pairs, left first. `adc` and `dac` are when the
 * sound system says `in` was heard and `out` will be, in seconds on its clock; 0 where it does not say. */
void aud_process(aud *a, const double *in, double *out, int frames, double adc, double dac, bool dropped);

/* Changes made between `aud_begin` and `aud_end` are heard together: half a change is heard as a click. */
void aud_begin(aud *a);
void aud_end(aud *a);
void aud_glide(aud *a, double seconds); /* fade from what plays now to what is set next */
void aud_align(aud *a, int slot, double hz); /* the phase it would have had at this pitch since time zero */
void aud_set_balance(aud *a, int slot, double left_re, double left_im, double right_re, double right_im);
void aud_set(aud *a, int slot, double hz, double amplitude, double phase);
double aud_clock_sec(aud *a); /* the speakers' clock */

/* The most either speaker is ever given, as a share of full scale, whatever is set above. */
void aud_set_ceiling(aud *a, double ceiling);
void aud_hush(aud *a); /* silence from the next block on, for good */

int64_t aud_heard(aud *a); /* microphone samples so far */
/* The latest `count` samples (at most what is kept and was heard); returns the number of the first one. */
int64_t aud_recent(aud *a, double *into, int64_t count, int64_t *copied);
int aud_slips(aud *a);               /* stalls since the start: each leaves the delay different */
double aud_late_sec(aud *a);          /* how much later the speakers are now heard, summed over the stalls that told */
int aud_unmeasured(aud *a);           /* stalls that did not tell */
double aud_loop_delay(aud *a);       /* speakers to microphone by the sound system's stamps, or -1 */
void aud_new_stream(aud *a);         /* before another device stream calls in */

#ifdef __APPLE__
typedef struct aud_stream aud_stream;
/* The built-in microphone and speakers as one private device at the core's rate. `block` 0 is the device's own
 * buffer. NULL if it cannot be opened, with why in `error`. */
aud_stream *aud_mac_open(aud *a, int block, char *error, int error_size);
double aud_mac_delay(aud_stream *s); /* speakers to microphone, as the devices report it */
void aud_mac_close(aud_stream *s);
/* The built-in speakers' volume, 0 to 100 as the menu bar shows it, or -1 where it cannot be read. */
int aud_mac_volume(void);
bool aud_mac_set_volume(int percent);
bool aud_mac_output_is_speakers(void); /* false with headphones or another output chosen */
void aud_mac_model(char *into, int size); /* such as "Mac14,7" */
#endif

#endif
