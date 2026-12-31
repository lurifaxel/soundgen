/* The built-in microphone and speakers on Core Audio. Start at `aud_mac_open`.
 *
 * The two are joined in a private aggregate device, so they share a clock (as scripts/native_delay_probe.c does).
 * The devices are found by being built in, not by name. Volume is the built-in speakers' own: no osascript. */
#ifdef __APPLE__
#include "CAudio.h"

#include <CoreAudio/CoreAudio.h>
#include <CoreFoundation/CoreFoundation.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/sysctl.h>

#define MOST_FRAMES 8192
#define MAX_DEVICES 64

struct aud_stream {
    aud *core;
    AudioDeviceID device, mic, speakers;
    AudioDeviceIOProcID proc;
    double rate, in_latency, out_latency; /* seconds */
    double mic_rate, speakers_rate;       /* as they were, to be put back; 0 where they were not changed */
    volatile bool overloaded;
    double in[MOST_FRAMES], out[2 * MOST_FRAMES];
};

static AudioObjectPropertyAddress at(AudioObjectPropertySelector selector, AudioObjectPropertyScope scope) {
    AudioObjectPropertyAddress address = {selector, scope, kAudioObjectPropertyElementMain};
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

/* The built-in device with channels that way. The headphone jack counts as built in too and has the data source
 * "hdpn", so it is passed over. */
static AudioDeviceID built_in(AudioObjectPropertyScope scope) {
    AudioObjectPropertyAddress address = at(kAudioHardwarePropertyDevices, kAudioObjectPropertyScopeGlobal);
    AudioDeviceID all[MAX_DEVICES];
    UInt32 size = sizeof all;
    if (AudioObjectGetPropertyData(kAudioObjectSystemObject, &address, 0, NULL, &size, all) != noErr) return 0;
    for (UInt32 i = 0; i < size / sizeof *all; i++) {
        if (number(all[i], kAudioDevicePropertyTransportType, kAudioObjectPropertyScopeGlobal) !=
                kAudioDeviceTransportTypeBuiltIn || channels(all[i], scope) == 0) continue;
        if (number(all[i], kAudioDevicePropertyDataSource, scope) == 'hdpn') continue;
        return all[i];
    }
    return 0;
}

static double rate_of(AudioDeviceID device) {
    Float64 rate = 0;
    get(device, kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal, sizeof rate, &rate);
    return rate;
}

/* Ask `device` to run at `wanted` and wait until it does, two seconds at most. Returns what it then runs at. */
static double set_rate(AudioDeviceID device, Float64 wanted) {
    AudioObjectPropertyAddress address = at(kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal);
    if (rate_of(device) != wanted) AudioObjectSetPropertyData(device, &address, 0, NULL, sizeof wanted, &wanted);
    for (int i = 0; i < 20 && rate_of(device) != wanted; i++) CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.1, false);
    return rate_of(device);
}

static double latency_frames(AudioDeviceID device, AudioObjectPropertyScope scope) {
    double frames = number(device, kAudioDevicePropertyLatency, scope) +
                    number(device, kAudioDevicePropertySafetyOffset, scope);
    AudioStreamID streams[32];
    UInt32 size = sizeof streams;
    AudioObjectPropertyAddress address = at(kAudioDevicePropertyStreams, scope);
    if (AudioObjectGetPropertyData(device, &address, 0, NULL, &size, streams) == noErr && size)
        frames += number(streams[0], kAudioStreamPropertyLatency, kAudioObjectPropertyScopeGlobal);
    return frames;
}

static CFDictionaryRef part(AudioDeviceID device, int drift_corrected) {
    CFStringRef uid = NULL;
    get(device, kAudioDevicePropertyDeviceUID, kAudioObjectPropertyScopeGlobal, sizeof uid, &uid);
    CFNumberRef correct = CFNumberCreate(NULL, kCFNumberIntType, &drift_corrected);
    const void *keys[] = {CFSTR(kAudioSubDeviceUIDKey), CFSTR(kAudioSubDeviceDriftCompensationKey)};
    const void *values[] = {uid, correct};
    CFDictionaryRef made = CFDictionaryCreate(NULL, keys, values, 2, &kCFTypeDictionaryKeyCallBacks,
                                              &kCFTypeDictionaryValueCallBacks);
    CFRelease(correct);
    CFRelease(uid);
    return made;
}

static AudioDeviceID join(AudioDeviceID mic, AudioDeviceID speakers) {
    const void *parts[] = {part(mic, 1), part(speakers, 0)}; /* the speakers keep time */
    CFArrayRef list = CFArrayCreate(NULL, parts, 2, &kCFTypeArrayCallBacks);
    CFStringRef main_uid = NULL;
    get(speakers, kAudioDevicePropertyDeviceUID, kAudioObjectPropertyScopeGlobal, sizeof main_uid, &main_uid);
    int hidden = 1;
    CFNumberRef yes = CFNumberCreate(NULL, kCFNumberIntType, &hidden);
    const void *keys[] = {CFSTR(kAudioAggregateDeviceUIDKey), CFSTR(kAudioAggregateDeviceNameKey),
                          CFSTR(kAudioAggregateDeviceIsPrivateKey), CFSTR(kAudioAggregateDeviceSubDeviceListKey),
                          CFSTR(kAudioAggregateDeviceMainSubDeviceKey)};
    const void *values[] = {CFSTR("soundgen.quiet"), CFSTR("Quiet"), yes, list, main_uid};
    CFDictionaryRef whole = CFDictionaryCreate(NULL, keys, values, 5, &kCFTypeDictionaryKeyCallBacks,
                                               &kCFTypeDictionaryValueCallBacks);
    AudioDeviceID joined = 0;
    if (AudioHardwareCreateAggregateDevice(whole, &joined) != noErr) joined = 0;
    CFRelease(whole);
    CFRelease(yes);
    CFRelease(main_uid);
    CFRelease(list);
    CFRelease(parts[0]);
    CFRelease(parts[1]);
    CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.5, false); /* it takes a moment to be ready */
    return joined;
}

static OSStatus cycle(AudioObjectID device, const AudioTimeStamp *now, const AudioBufferList *input,
                      const AudioTimeStamp *input_time, AudioBufferList *output, const AudioTimeStamp *output_time,
                      void *data) {
    (void)device;
    (void)now;
    aud_stream *s = data;
    for (UInt32 i = 0; i < output->mNumberBuffers; i++)
        memset(output->mBuffers[i].mData, 0, output->mBuffers[i].mDataByteSize);
    /* The microphone's channels come first; the speakers' are the last two-channel buffer or buffers. */
    if (!input->mNumberBuffers || !output->mNumberBuffers) return noErr;
    const AudioBuffer *heard = &input->mBuffers[0];
    int stride = (int)heard->mNumberChannels;
    int frames = (int)(heard->mDataByteSize / (sizeof(float) * (size_t)stride));
    if (frames <= 0 || frames > MOST_FRAMES) return noErr;
    for (int n = 0; n < frames; n++) s->in[n] = ((const float *)heard->mData)[n * stride];
    aud_process(s->core, s->in, s->out, frames, input_time->mSampleTime / s->rate - s->in_latency,
                output_time->mSampleTime / s->rate + s->out_latency, s->overloaded);
    s->overloaded = false;
    int speaker = 0;
    for (UInt32 i = 0; i < output->mNumberBuffers && speaker < 2; i++) {
        AudioBuffer *buffer = &output->mBuffers[i];
        int wide = (int)buffer->mNumberChannels;
        int room = (int)(buffer->mDataByteSize / (sizeof(float) * (size_t)wide));
        for (int c = 0; c < wide && speaker < 2; c++, speaker++)
            for (int n = 0; n < frames && n < room; n++)
                ((float *)buffer->mData)[n * wide + c] = (float)s->out[2 * n + speaker];
    }
    return noErr;
}

static OSStatus overload(AudioObjectID object, UInt32 count, const AudioObjectPropertyAddress *addresses, void *data) {
    (void)object;
    (void)count;
    (void)addresses;
    ((aud_stream *)data)->overloaded = true;
    return noErr;
}

static aud_stream *fail(aud_stream *s, char *error, int size, const char *why) {
    snprintf(error, (size_t)size, "%s", why);
    aud_mac_close(s);
    return NULL;
}

aud_stream *aud_mac_open(aud *core, int block, char *error, int error_size) {
    aud_stream *s = calloc(1, sizeof *s);
    s->core = core;
    s->mic = built_in(kAudioObjectPropertyScopeInput);
    s->speakers = built_in(kAudioObjectPropertyScopeOutput);
    if (!s->mic || !s->speakers) return fail(s, error, error_size, "no built-in microphone and speakers");
    /* The joined device takes its rate from its parts, so each is set first: a microphone left at 44.1 kHz by
     * another program keeps the whole from running at 48 kHz. */
    double mic_was = rate_of(s->mic), speakers_was = rate_of(s->speakers);
    double mic_is = set_rate(s->mic, 48000), speakers_is = set_rate(s->speakers, 48000);
    if (mic_was != mic_is) s->mic_rate = mic_was;
    if (speakers_was != speakers_is) s->speakers_rate = speakers_was;
    s->device = join(s->mic, s->speakers);
    if (!s->device) return fail(s, error, error_size, "could not join the microphone and speakers");
    double rate = set_rate(s->device, 48000);
    if (rate != 48000) {
        char why[120];
        snprintf(why, sizeof why, "the Mac's sound does not run at 48 kHz: microphone %.0f, speakers %.0f, both %.0f",
                 mic_is, speakers_is, rate);
        return fail(s, error, error_size, why);
    }
    s->rate = rate;
    if (block > 0) {
        UInt32 frames = (UInt32)block;
        AudioObjectPropertyAddress size_at = at(kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);
        AudioObjectSetPropertyData(s->device, &size_at, 0, NULL, sizeof frames, &frames);
    }
    s->in_latency = latency_frames(s->mic, kAudioObjectPropertyScopeInput) / rate;
    s->out_latency = latency_frames(s->speakers, kAudioObjectPropertyScopeOutput) / rate;
    AudioObjectPropertyAddress over = at(kAudioDeviceProcessorOverload, kAudioObjectPropertyScopeGlobal);
    AudioObjectAddPropertyListener(s->device, &over, overload, s);
    aud_new_stream(core);
    if (AudioDeviceCreateIOProcID(s->device, cycle, s, &s->proc) != noErr ||
        AudioDeviceStart(s->device, s->proc) != noErr)
        return fail(s, error, error_size, "the sound would not start");
    return s;
}

double aud_mac_delay(aud_stream *s) {
    UInt32 buffer = number(s->device, kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);
    return s->in_latency + s->out_latency + 2.0 * buffer / s->rate;
}

void aud_mac_close(aud_stream *s) {
    if (!s) return;
    if (s->proc) {
        AudioDeviceStop(s->device, s->proc);
        AudioDeviceDestroyIOProcID(s->device, s->proc);
    }
    if (s->device) {
        AudioObjectPropertyAddress over = at(kAudioDeviceProcessorOverload, kAudioObjectPropertyScopeGlobal);
        AudioObjectRemovePropertyListener(s->device, &over, overload, s);
        AudioHardwareDestroyAggregateDevice(s->device);
    }
    if (s->mic_rate) set_rate(s->mic, s->mic_rate);
    if (s->speakers_rate) set_rate(s->speakers, s->speakers_rate);
    free(s);
}

/* The speakers' volume sits on the main element on some Macs and on the two channels on others. */
static int volume_elements(AudioDeviceID speakers, AudioObjectPropertyElement *found) {
    AudioObjectPropertyAddress address = at(kAudioDevicePropertyVolumeScalar, kAudioObjectPropertyScopeOutput);
    if (AudioObjectHasProperty(speakers, &address)) {
        found[0] = kAudioObjectPropertyElementMain;
        return 1;
    }
    int count = 0;
    for (AudioObjectPropertyElement channel = 1; channel <= 2; channel++) {
        address.mElement = channel;
        if (AudioObjectHasProperty(speakers, &address)) found[count++] = channel;
    }
    return count;
}

int aud_mac_volume(void) {
    AudioDeviceID speakers = built_in(kAudioObjectPropertyScopeOutput);
    AudioObjectPropertyElement elements[2];
    int count = speakers ? volume_elements(speakers, elements) : 0;
    float loudest = -1;
    for (int i = 0; i < count; i++) {
        AudioObjectPropertyAddress address = at(kAudioDevicePropertyVolumeScalar, kAudioObjectPropertyScopeOutput);
        address.mElement = elements[i];
        float value = 0;
        UInt32 size = sizeof value;
        if (AudioObjectGetPropertyData(speakers, &address, 0, NULL, &size, &value) != noErr) return -1;
        if (value > loudest) loudest = value;
    }
    return loudest < 0 ? -1 : (int)lroundf(100 * loudest);
}

bool aud_mac_set_volume(int percent) {
    AudioDeviceID speakers = built_in(kAudioObjectPropertyScopeOutput);
    AudioObjectPropertyElement elements[2];
    int count = speakers ? volume_elements(speakers, elements) : 0;
    float value = (float)percent / 100;
    bool done = count > 0;
    for (int i = 0; i < count; i++) {
        AudioObjectPropertyAddress address = at(kAudioDevicePropertyVolumeScalar, kAudioObjectPropertyScopeOutput);
        address.mElement = elements[i];
        done = AudioObjectSetPropertyData(speakers, &address, 0, NULL, sizeof value, &value) == noErr && done;
    }
    return done;
}

bool aud_mac_output_is_speakers(void) {
    AudioDeviceID chosen = 0;
    get(kAudioObjectSystemObject, kAudioHardwarePropertyDefaultOutputDevice, kAudioObjectPropertyScopeGlobal,
        sizeof chosen, &chosen);
    return chosen && chosen == built_in(kAudioObjectPropertyScopeOutput);
}

void aud_mac_model(char *into, int size) {
    size_t length = (size_t)size;
    into[0] = 0;
    sysctlbyname("hw.model", into, &length, NULL, 0);
}
#endif
