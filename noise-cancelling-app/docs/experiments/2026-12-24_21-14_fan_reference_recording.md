# Experiment: what is in the fan noise, and keeping it for later

## Status
- `done`
- Start time: 2026-12-24:21-14-49 UTC
- End time:   60 s later

Written after the recording, which was made at the person's request when a fan sound started.

## Purpose
Keep a recording of the fan to replay in simulations, and see whether it has tones the app could cancel.

## Hypothesis
None was written down.

## Control
Nothing played. Mac volume 40. No experiment was running.

## Variable
None. One recording, compared with the [21:10 room check](2026-12-24_21-10_room_sound_check_new_room.md).

## Primary Metric
Steady tones at least 20 dB above their surroundings.

## Stop Condition
One 60 s recording.

## Setup
- Device(s): MacBook (M1 Pro) microphone and the phone microphone. The second room.
- Signal type: a fan sound of unknown source.
- Commit hash: `b3f5333`

## Setup Command
None.

## Run Command
Checked first with `pgrep` that no experiment was running, and with `adb` that the phone was unlocked
(`L` is 0). Run from a scratch folder; `<repo>` is the soundgen checkout.

```bash
L=$($ADB shell dumpsys window 2>/dev/null | grep -c 'isKeyguardShowing=true')
PYTHONDONTWRITEBYTECODE=1 <repo>/noise-cancelling-app/.venv/bin/python ref.py $L
```

Mac: `MacBook Pro Microphone`, 48000 Hz, mono float32. Phone: the running app over the phone server, a
`mic_meter` command with `STEADY_MIC` and a 60 s raw capture at 48000 Hz. The two clips start a fraction of
a second apart and are not sample-aligned.

`ref.py` prints band levels 3 dB too high (a normalisation error). Subtract 3 dB from them.

```python
import sys,time,json,shutil,datetime,subprocess
from pathlib import Path
R=Path('<repo>/noise-cancelling-app');sys.path.insert(0,str(R))
import numpy as np,sounddevice as sd
from scipy.io import wavfile
from noise_cancelling.play.devices import resolve_input_device
from noise_cancelling.listen.tones import find_tones
FS=48000;SEC=60;locked=sys.argv[1]!='0'
now=datetime.datetime.now(datetime.UTC)
out=R/'runs/reference_sounds/2026-12-24_fan_axel_second_room';out.mkdir(parents=True,exist_ok=False)
def load():return subprocess.run('uptime; pmset -g therm; ps -Ao pcpu,comm -r | head -6 | sed "s#/.*/##"',shell=True,capture_output=True,text=True).stdout
before=load()
x=sd.rec(SEC*FS,samplerate=FS,channels=1,dtype='float32',device=resolve_input_device('MacBook Pro Microphone'))
phone_note='not recorded (phone locked)'
if not locked:
    try:
        from noise_cancelling.phone.client import STEADY_MIC,Phone,_wait_for_file
        from noise_cancelling.phone.commands import build_mic_meter_command
        from noise_cancelling.phone.requests import post_phone_command
        U='http://127.0.0.1:8765';p=Phone(U,R,STEADY_MIC);cid='fan-'+now.strftime('%Y%m%d-%H%M%S')
        post_phone_command(U,build_mic_meter_command(True,mic_config=STEADY_MIC,raw_capture={"enabled":True,"capture_id":cid,"label":"reading","sample_rate":FS,"target_duration_sec":float(SEC)}))
        sd.wait()
        done=R/p._get('/api/state',timeout=5)['run_dir_path']/'phone_raw_audio'/f'{cid}_reading.json';_wait_for_file(done,45,cid)
        shutil.copy(done.with_suffix('.wav'),out/'phone.wav');phone_note='recorded'
    except Exception as e:phone_note=f'not recorded ({e})'
sd.wait();wavfile.write(out/'mac.wav',FS,x[:,0]);after=load()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','--short','HEAD'],text=True).strip()
(out/'README.txt').write_text(f"Reference recording: a fan-like sound that had just started, second room of 2026-12-24.\nStart (UTC): {now.isoformat(timespec='seconds')}\nDuration: {SEC} s, {FS} Hz\nDevice: MacBook Pro Microphone (mac.wav, mono float32). Phone: {phone_note}.\nNothing was played. Commit: {commit}.\nSource of the sound: unknown.\n")
print(now.isoformat(timespec='seconds'),'phone',phone_note,commit);print('BEFORE',before);print('AFTER',after)
db=lambda v:round(float(20*np.log10(max(v,1e-12))),1)
for n in ('mac','phone'):
    f=out/(n+'.wav')
    if not f.exists():continue
    r,y=wavfile.read(f);y=y.astype(float)/(np.iinfo(y.dtype).max if y.dtype.kind=='i' else 1)
    print('==',n,'rms',db(y.std()),'peak',db(np.abs(y).max()),'per3s',[db(y[i*3*r:(i+1)*3*r].std()) for i in range(20)])
    sp=np.abs(np.fft.rfft(y.reshape(-1)[:len(y)//r*r].reshape(-1,r)*np.hanning(r),axis=1))**2;m=sp.mean(0)*2/(np.hanning(r).sum()**2)*2/1.5
    print('bands',{f'{a}-{b}':round(float(10*np.log10(m[a:b].sum()+1e-20)),1) for a,b in ((20,60),(60,150),(150,300),(300,600),(600,1200),(1200,2400),(2400,4800),(4800,12000),(12000,20000))})
    for q in find_tones(y,r,max_tones=8):print('full %.2f %.1f prom %.1f'%(q['frequency_hz'],q['magnitude_dbfs'],q['prominence_db']))
    S=[find_tones(y[i*3*r:(i+1)*3*r],r) for i in range(20)]
    g=[]
    for t in sorted((t['frequency_hz'],t['magnitude_dbfs'],t['prominence_db'],i) for i,s in enumerate(S) for t in s):
        if g and t[0]-g[-1][-1][0]<2:g[-1].append(t)
        else:g.append([t])
    for h in sorted(g,key=len,reverse=True)[:8]:
        a=np.array(h);print('slice tone %.2f-%.2f Hz in %d/20 level %.1f..%.1f prom %.1f..%.1f'%(a[:,0].min(),a[:,0].max(),len(set(a[:,3])),a[:,1].min(),a[:,1].max(),a[:,2].min(),a[:,2].max()))
```

## Procedure
Record both microphones, find tones.

## Expected Failure Mode
Mostly broadband noise, with no tone to lock on to.

## Artifacts
- `runs/reference_sounds/2026-12-24_fan_axel_second_room/` on the Mac only: `mac.wav`, `phone.wav`, `README.txt`

## Results
RMS -57.7 dBFS on both microphones, about 14 dB above the Mac's -72.0 at 21:10. Much of the energy is below
60 Hz.

| Tone | Mac: level, prominence, slices | Phone: level, prominence, slices |
| --- | --- | --- |
| 100.0 Hz | -67 dBFS, 39 dB, 20 of 20 | -73 dBFS, 38 dB, 20 of 20 |
| 124.7 Hz | -76 dBFS, 29 dB, 17 of 20 | -81 dBFS, 28 dB, 10 of 20 |
| 166.3 Hz | -77 dBFS, 29 dB, 19 of 20 | -78 dBFS, 30 dB, 18 of 20 |

The phone also found weak tones at 640 and 666 Hz.

## Decision
- `hold`: kept as a reference recording.

## Conclusion
There are tones to cancel at 100, 125 and 166 Hz. The broadband part is out of reach of a tone follower.
The phone hears 100 Hz, so the hum noted at 21:10 is a sound in the room. That it is not the Mac's own fan
is a judgement from low load and no thermal warning; fan speed could not be read.

## Next Step
Replay the recording in a simulation of these three tones.

## Notes
None.
