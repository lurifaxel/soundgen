/* How short can the delay from microphone to speaker get on this Mac, straight on Core Audio?
 *
 *     sh scripts/native_delay_probe.sh                  built-in microphone and speakers, about a minute
 *     sh scripts/native_delay_probe.sh --list           devices and the latencies Core Audio reports; silent
 *     sh scripts/native_delay_probe.sh --mic "External Microphone"          a wired headset's microphone
 *     sh scripts/native_delay_probe.sh --mic "External Microphone" --speakers "External Headphones"
 *
 * With a headset's microphone, lay it by the Mac's speaker. With its earpiece too, take the headset off your
 * ears and hold an earpiece against its microphone.
 * For each sample rate and buffer size it plays the quiet test's sweep three times (4% of full scale, one
 * channel) and finds it in the recording. The microphone is never passed on to a speaker. Microphone and
 * speakers that are separate devices are joined in a private aggregate device, as an app would run them.
 * Start at main(); each run is also saved in runs/delay_probe/.
 */
#include <CoreAudio/CoreAudio.h>
#include <CoreFoundation/CoreFoundation.h>
#include <math.h>
#include <signal.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define AMPLITUDE 0.04
#define SWEEP_SEC 0.25
#define GAP_SEC 0.6
#define REPEATS 3
#define MAX_DEVICES 64

static FILE *saved;
static volatile sig_atomic_t stopping;

static void say(const char *format, ...) {
    va_list args;
    va_start(args, format);
    vprintf(format, args);
    va_end(args);
    fflush(stdout);
    if (saved) {
        va_start(args, format);
        vfprintf(saved, format, args);
        va_end(args);
        fflush(saved);
    }
}

static void interrupt(int number) {
    (void)number;
    stopping = 1;
}

/* ---- reading Core Audio's properties ---- */

static AudioObjectPropertyAddress at(AudioObjectPropertySelector selector, AudioObjectPropertyScope scope) {
    AudioObjectPropertyAddress address = {selector, scope, 0 /* the main element */};
    return address;
}

static bool get(AudioObjectID object, AudioObjectPropertySelector selector, AudioObjectPropertyScope scope,
                UInt32 size, void *value) {
    AudioObjectPropertyAddress address = at(selector, scope);
    return AudioObjectGetPropertyData(object, &address, 0, NULL, &size, value) == noErr;
}

static UInt32 number(AudioObjectID object, AudioObjectPropertySelector selector, AudioObjectPropertyScope scope) {
    UInt32 value = 0;
    get(object, selector, scope, sizeof value, &value);
    return value;
}

static double rate_of(AudioDeviceID device) {
    Float64 rate = 0;
    get(device, kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal, sizeof rate, &rate);
    return rate;
}

static void text(AudioObjectID object, AudioObjectPropertySelector selector, char *out, size_t size) {
    CFStringRef value = NULL;
    out[0] = 0;
    if (get(object, selector, kAudioObjectPropertyScopeGlobal, sizeof value, &value) && value) {
        CFStringGetCString(value, out, (CFIndex)size, kCFStringEncodingUTF8);
        CFRelease(value);
    }
}

static int channels(AudioDeviceID device, AudioObjectPropertyScope scope) {
    AudioObjectPropertyAddress address = at(kAudioDevicePropertyStreamConfiguration, scope);
    UInt32 size = 0;
    if (AudioObjectGetPropertyDataSize(device, &address, 0, NULL, &size) != noErr || size == 0) return 0;
    AudioBufferList *list = malloc(size);
    int count = 0;
    if (AudioObjectGetPropertyData(device, &address, 0, NULL, &size, list) == noErr)
        for (UInt32 i = 0; i < list->mNumberBuffers; i++) count += (int)list->mBuffers[i].mNumberChannels;
    free(list);
    return count;
}

static UInt32 stream_latency(AudioDeviceID device, AudioObjectPropertyScope scope) {
    AudioStreamID streams[32];
    UInt32 size = sizeof streams;
    AudioObjectPropertyAddress address = at(kAudioDevicePropertyStreams, scope);
    if (AudioObjectGetPropertyData(device, &address, 0, NULL, &size, streams) != noErr || size == 0) return 0;
    return number(streams[0], kAudioStreamPropertyLatency, kAudioObjectPropertyScopeGlobal);
}

static void report(AudioDeviceID device, AudioObjectPropertyScope scope) {
    char name[256];
    text(device, kAudioObjectPropertyName, name, sizeof name);
    double rate = rate_of(device);
    UInt32 latency = number(device, kAudioDevicePropertyLatency, scope);
    UInt32 safety = number(device, kAudioDevicePropertySafetyOffset, scope);
    UInt32 stream = stream_latency(device, scope);
    UInt32 buffer = number(device, kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);
    AudioValueRange range = {0, 0};
    get(device, kAudioDevicePropertyBufferFrameSizeRange, kAudioObjectPropertyScopeGlobal, sizeof range, &range);
    say("%s %s at %.0f Hz, in samples: device %u, stream %u, safety offset %u (together %.1f ms); "
        "buffer %u (%.0f to %.0f)\n",
        scope == kAudioObjectPropertyScopeInput ? "microphone" : "speakers  ", name, rate, latency, stream, safety,
        rate > 0 ? 1000.0 * (latency + stream + safety) / rate : 0.0, buffer, range.mMinimum, range.mMaximum);
}

static int devices(AudioDeviceID *found) {
    AudioObjectPropertyAddress address = at(kAudioHardwarePropertyDevices, kAudioObjectPropertyScopeGlobal);
    UInt32 size = MAX_DEVICES * sizeof(AudioDeviceID);
    if (AudioObjectGetPropertyData(kAudioObjectSystemObject, &address, 0, NULL, &size, found) != noErr) return 0;
    return (int)(size / sizeof(AudioDeviceID));
}

/* The device whose name holds `part` and has channels that way; without a part, the Mac's own one (the headphone
 * jack counts as built in too, so the name is asked first). */
static AudioDeviceID find(const char *part, AudioObjectPropertyScope scope) {
    AudioDeviceID all[MAX_DEVICES];
    int count = devices(all);
    AudioDeviceID built = kAudioObjectUnknown;
    for (int i = 0; i < count; i++) {
        char name[256];
        text(all[i], kAudioObjectPropertyName, name, sizeof name);
        if (channels(all[i], scope) == 0) continue;
        if (part) {
            if (strcasestr(name, part)) return all[i];
        } else if (number(all[i], kAudioDevicePropertyTransportType, kAudioObjectPropertyScopeGlobal) ==
                   kAudioDeviceTransportTypeBuiltIn) {
            if (strcasestr(name, "MacBook")) return all[i];
            if (!built) built = all[i];
        }
    }
    return built;
}

/* ---- playing the sweeps and recording them ---- */

typedef struct {
    float *out, *in;
    long length, at;
    int in_channel, out_channel;
    double expected; /* sample time of the next cycle */
    volatile int overloads, gaps;
    volatile bool done;
} Run;

static float *channel(const AudioBufferList *list, int wanted, int *stride, long *frames) {
    for (UInt32 i = 0; i < list->mNumberBuffers; i++) {
        int here = (int)list->mBuffers[i].mNumberChannels;
        if (wanted < here) {
            *stride = here;
            *frames = (long)(list->mBuffers[i].mDataByteSize / (sizeof(float) * (size_t)here));
            return (float *)list->mBuffers[i].mData + wanted;
        }
        wanted -= here;
    }
    return NULL;
}

static OSStatus cycle(AudioObjectID device, const AudioTimeStamp *now, const AudioBufferList *input,
                      const AudioTimeStamp *input_time, AudioBufferList *output, const AudioTimeStamp *output_time,
                      void *data) {
    (void)device;
    (void)now;
    (void)input_time;
    Run *run = data;
    for (UInt32 i = 0; i < output->mNumberBuffers; i++)
        memset(output->mBuffers[i].mData, 0, output->mBuffers[i].mDataByteSize);
    int in_stride, out_stride;
    long in_frames = 0, out_frames = 0;
    float *heard = channel(input, run->in_channel, &in_stride, &in_frames);
    float *played = channel(output, run->out_channel, &out_stride, &out_frames);
    if (!heard || !played) return noErr;
    if (run->at > 0 && fabs(output_time->mSampleTime - run->expected) > 0.5) run->gaps++;
    run->expected = output_time->mSampleTime + (double)out_frames;
    long frames = in_frames < out_frames ? in_frames : out_frames;
    for (long n = 0; n < frames && run->at < run->length; n++, run->at++) {
        played[n * out_stride] = run->out[run->at];
        run->in[run->at] = heard[n * in_stride];
    }
    if (run->at >= run->length) run->done = true;
    return noErr;
}

static OSStatus overload(AudioObjectID object, UInt32 count, const AudioObjectPropertyAddress *addresses, void *data) {
    (void)object;
    (void)count;
    (void)addresses;
    ((Run *)data)->overloads++;
    return noErr;
}

static void sweep(float *out, long length, double rate) {
    double low = 200.0, high = 4000.0;
    for (long n = 0; n < length; n++) {
        double t = n / rate;
        double window = 0.5 - 0.5 * cos(2 * M_PI * n / (length - 1));
        out[n] = (float)(AMPLITUDE * sqrt(window) *
                         sin(2 * M_PI * (low * t + (high - low) * t * t / (2 * SWEEP_SEC))));
    }
}

/* Where `chirp` best fits in `heard`, in samples; -1 if it does not stand out. */
static long find_sweep(const float *heard, long room, const float *chirp, long length) {
    double best = 0, total = 0;
    long where = -1;
    for (long lag = 0; lag < room; lag++) {
        double sum = 0;
        for (long n = 0; n < length; n++) sum += (double)heard[lag + n] * chirp[n];
        sum = fabs(sum);
        total += sum;
        if (sum > best) {
            best = sum;
            where = lag;
        }
    }
    return best > 8 * total / room ? where : -1;
}

static AudioDeviceID join(AudioDeviceID mic, AudioDeviceID speakers) {
    char mic_uid[256], speaker_uid[256];
    text(mic, kAudioDevicePropertyDeviceUID, mic_uid, sizeof mic_uid);
    text(speakers, kAudioDevicePropertyDeviceUID, speaker_uid, sizeof speaker_uid);
    CFMutableArrayRef parts = CFArrayCreateMutable(NULL, 0, &kCFTypeArrayCallBacks);
    const char *uids[2] = {mic_uid, speaker_uid};
    for (int i = 0; i < 2; i++) {
        CFMutableDictionaryRef part = CFDictionaryCreateMutable(NULL, 0, &kCFTypeDictionaryKeyCallBacks,
                                                                &kCFTypeDictionaryValueCallBacks);
        CFStringRef uid = CFStringCreateWithCString(NULL, uids[i], kCFStringEncodingUTF8);
        int drift = i == 0; /* the speakers keep time; the microphone is corrected to them */
        CFNumberRef correct = CFNumberCreate(NULL, kCFNumberIntType, &drift);
        CFDictionarySetValue(part, CFSTR(kAudioSubDeviceUIDKey), uid);
        CFDictionarySetValue(part, CFSTR(kAudioSubDeviceDriftCompensationKey), correct);
        CFArrayAppendValue(parts, part);
        CFRelease(uid);
        CFRelease(correct);
        CFRelease(part);
    }
    CFMutableDictionaryRef whole = CFDictionaryCreateMutable(NULL, 0, &kCFTypeDictionaryKeyCallBacks,
                                                             &kCFTypeDictionaryValueCallBacks);
    CFStringRef main_uid = CFStringCreateWithCString(NULL, speaker_uid, kCFStringEncodingUTF8);
    int hidden = 1;
    CFNumberRef yes = CFNumberCreate(NULL, kCFNumberIntType, &hidden);
    CFDictionarySetValue(whole, CFSTR(kAudioAggregateDeviceUIDKey), CFSTR("soundgen.delay-probe"));
    CFDictionarySetValue(whole, CFSTR(kAudioAggregateDeviceNameKey), CFSTR("delay probe"));
    CFDictionarySetValue(whole, CFSTR(kAudioAggregateDeviceIsPrivateKey), yes);
    CFDictionarySetValue(whole, CFSTR(kAudioAggregateDeviceSubDeviceListKey), parts);
    CFDictionarySetValue(whole, CFSTR(kAudioAggregateDeviceMainSubDeviceKey), main_uid);
    AudioDeviceID joined = kAudioObjectUnknown;
    if (AudioHardwareCreateAggregateDevice(whole, &joined) != noErr) joined = kAudioObjectUnknown;
    CFRelease(main_uid);
    CFRelease(yes);
    CFRelease(parts);
    CFRelease(whole);
    CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.5, false); /* it takes a moment to be ready */
    return joined;
}

static bool set_rate(AudioDeviceID device, double wanted) {
    AudioObjectPropertyAddress address = at(kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal);
    Float64 rate = wanted;
    if (rate_of(device) == wanted) return true;
    AudioObjectSetPropertyData(device, &address, 0, NULL, sizeof rate, &rate);
    for (int i = 0; i < 20 && rate_of(device) != wanted; i++) usleep(100000);
    return rate_of(device) == wanted;
}

/* One rate and buffer size: the three round trips and the dropouts, as a line. */
static void measure(AudioDeviceID device, AudioDeviceID mic, AudioDeviceID speakers, double rate, UInt32 buffer) {
    AudioObjectPropertyAddress size_at = at(kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);
    AudioObjectPropertyAddress over_at = at(kAudioDeviceProcessorOverload, kAudioObjectPropertyScopeGlobal);
    AudioObjectSetPropertyData(device, &size_at, 0, NULL, sizeof buffer, &buffer);
    UInt32 got = number(device, kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);

    long chirp_length = (long)(SWEEP_SEC * rate), gap = (long)(GAP_SEC * rate);
    Run run = {0};
    run.length = gap + REPEATS * (chirp_length + gap);
    run.out = calloc((size_t)run.length, sizeof(float));
    run.in = calloc((size_t)run.length, sizeof(float));
    run.out_channel = device != speakers && mic != speakers ? channels(mic, kAudioObjectPropertyScopeOutput) : 0;
    float *chirp = calloc((size_t)chirp_length, sizeof(float));
    sweep(chirp, chirp_length, rate);
    for (int i = 0; i < REPEATS; i++)
        memcpy(run.out + gap + i * (chirp_length + gap), chirp, (size_t)chirp_length * sizeof(float));

    AudioDeviceIOProcID proc = NULL;
    AudioObjectAddPropertyListener(device, &over_at, overload, &run);
    OSStatus status = AudioDeviceCreateIOProcID(device, cycle, &run, &proc);
    if (status == noErr) status = AudioDeviceStart(device, proc);
    if (status == noErr) {
        for (int i = 0; i < 100 && !run.done && !stopping; i++) CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.1, false);
        AudioDeviceStop(device, proc);
    }
    if (proc) AudioDeviceDestroyIOProcID(device, proc);
    AudioObjectRemovePropertyListener(device, &over_at, overload, &run);

    say("%6.0f %6u  ", rate, got);
    if (status != noErr || !run.done) {
        say("did not run (status %d, %ld of %ld samples)\n", (int)status, run.at, run.length);
    } else {
        double loudest = 0;
        for (long n = 0; n < run.length; n++) loudest = fmax(loudest, fabs(run.in[n]));
        for (int i = 0; i < REPEATS; i++) {
            long start = gap + i * (chirp_length + gap);
            long found = find_sweep(run.in + start, gap, chirp, chirp_length);
            if (found < 0) say("  not heard");
            else say("  %7.1f ms", 1000.0 * found / rate);
        }
        say("   dropouts %d, gaps %d%s\n", run.overloads, run.gaps,
            loudest == 0 ? "   (the microphone gave only silence: allow it for Terminal)" : "");
    }
    free(run.out);
    free(run.in);
    free(chirp);
}

int main(int argc, char **argv) {
    const char *mic_part = NULL, *speaker_part = NULL;
    bool list = false;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--list")) list = true;
        else if (!strcmp(argv[i], "--mic") && i + 1 < argc) mic_part = argv[++i];
        else if (!strcmp(argv[i], "--speakers") && i + 1 < argc) speaker_part = argv[++i];
        else {
            fprintf(stderr, "usage: %s [--list] [--mic NAME] [--speakers NAME]\n", argv[0]);
            return 2;
        }
    }
    char path[128];
    time_t now = time(NULL);
    mkdir("runs", 0755);
    mkdir("runs/delay_probe", 0755);
    strftime(path, sizeof path, "runs/delay_probe/native-%Y%m%d-%H%M%S.txt", gmtime(&now));
    saved = fopen(path, "w");

    AudioDeviceID mic = find(mic_part, kAudioObjectPropertyScopeInput);
    AudioDeviceID speakers = find(speaker_part, kAudioObjectPropertyScopeOutput);
    if (list || !mic || !speakers) {
        AudioDeviceID all[MAX_DEVICES];
        int count = devices(all);
        for (int i = 0; i < count; i++) {
            if (channels(all[i], kAudioObjectPropertyScopeInput)) report(all[i], kAudioObjectPropertyScopeInput);
            if (channels(all[i], kAudioObjectPropertyScopeOutput)) report(all[i], kAudioObjectPropertyScopeOutput);
        }
        if (!list) say("no such microphone or speakers\n");
        return list ? 0 : 1;
    }

    signal(SIGINT, interrupt);
    char mic_name[256], speaker_name[256];
    text(mic, kAudioObjectPropertyName, mic_name, sizeof mic_name);
    text(speakers, kAudioObjectPropertyName, speaker_name, sizeof speaker_name);
    say("playing on: %s; listening on: %s\n", speaker_name, mic_name);
    double mic_rate = rate_of(mic), speaker_rate = rate_of(speakers);
    static const double rates[] = {48000, 96000};
    static const UInt32 buffers[] = {16, 32, 64, 128, 256};
    for (int r = 0; r < 2 && !stopping; r++) {
        if (!set_rate(mic, rates[r]) || !set_rate(speakers, rates[r])) {
            say("\n%.0f Hz is not offered by both devices\n", rates[r]);
            continue;
        }
        say("\n");
        report(mic, kAudioObjectPropertyScopeInput);
        report(speakers, kAudioObjectPropertyScopeOutput);
        AudioDeviceID device = mic == speakers ? speakers : join(mic, speakers);
        if (!device) {
            say("could not join the two devices\n");
            continue;
        }
        say("  rate buffer   round trips                          (buffer is in samples)\n");
        for (size_t b = 0; b < sizeof buffers / sizeof *buffers && !stopping; b++)
            measure(device, mic, speakers, rates[r], buffers[b]);
        if (device != speakers) AudioHardwareDestroyAggregateDevice(device);
        CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.3, false);
    }
    set_rate(mic, mic_rate); /* as they were */
    set_rate(speakers, speaker_rate);
    say("\nsaved in %s\n", path);
    if (saved) fclose(saved);
    return 0;
}
