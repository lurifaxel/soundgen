# Experiment: is the room's own sound enough to cancel?

## Status
- `done`
- Start time: 2026-12-24:20-51-28 UTC
- End time:   30 s later

Written after the recording, which was made at the person's request.

## Purpose
Decide whether the sound already in the room can serve as the noise for [the first test](../first-test.md).

## Hypothesis
None was written down. The person had noted that the sound is quite faint.

## Control
Nothing played. Mac volume 40.

## Variable
None: one recording.

## Primary Metric
A steady tone at least 20 dB above its surroundings, which is what the app picks up by default.

## Stop Condition
One 30 s recording.

## Setup
- Device(s): MacBook microphone and the Pixel phone on USB, recording at once.
- Signal type: whatever was in the room.
- Commit hash: `b3f5333`
- Hardware check: no zero-filled stretches in either recording.

## Setup Command
None beyond the testbed already running.

## Run Command
From the repo root, with the two scripts below saved in a folder outside the repo (`<scratch>`), then
`<repo>` and the folder name in the second script set to match:

```bash
PYTHONDONTWRITEBYTECODE=1 <repo>/noise-cancelling-app/.venv/bin/python <scratch>/room.py
<repo>/noise-cancelling-app/.venv/bin/python <scratch>/an.py
```

`room.py`, the recording:

```python
import sys,time,json,shutil,datetime
from pathlib import Path
R=Path('<repo>/noise-cancelling-app');sys.path.insert(0,str(R))
import numpy as np,sounddevice as sd
from scipy.io import wavfile
from noise_cancelling.play.devices import resolve_input_device
from noise_cancelling.phone.client import STEADY_MIC,Phone,_wait_for_file
from noise_cancelling.phone.commands import build_mic_meter_command
from noise_cancelling.phone.requests import post_phone_command
U='http://127.0.0.1:8765';FS=48000
name=datetime.datetime.now(datetime.UTC).strftime('%Y%m%d-%H%M%S')
out=R/'runs/room_check'/name;out.mkdir(parents=True)
phone=Phone(U,R,STEADY_MIC)
time.sleep(10)
x=sd.rec(30*FS,samplerate=FS,channels=1,dtype='float32',device=resolve_input_device('MacBook Pro Microphone'))
try:
    post_phone_command(U,build_mic_meter_command(True,mic_config=STEADY_MIC,raw_capture={"enabled":True,"capture_id":'room-'+name,"label":"reading","sample_rate":FS,"target_duration_sec":30.0}))
except Exception as e:print('phone command failed',e)
sd.wait();wavfile.write(out/'mac.wav',FS,x[:,0])
try:
    d=R/phone._get('/api/state',timeout=5)['run_dir_path']/'phone_raw_audio'
    done=d/f'room-{name}_reading.json';_wait_for_file(done,45,'room-'+name)
    shutil.copy(done,out/'phone.json');shutil.copy(done.with_suffix('.wav'),out/'phone.wav')
    print((out/'phone.json').read_text())
except Exception as e:print('phone recording failed:',e)
print(out)
```

`an.py`, the analysis. The level it prints as `>100Hz` is in fact above 60 Hz, after the first second:

```python
import sys,numpy as np
from scipy.io import wavfile
sys.path.insert(0,'<repo>/noise-cancelling-app')
from noise_cancelling.listen.tones import find_tones
D='<repo>/noise-cancelling-app/runs/room_check/20261224-205128/'
FS=48000
db=lambda v:20*np.log10(max(v,1e-12))
def amp(x,f,s=0):
    w=np.hanning(len(x));n=np.arange(s,s+len(x))
    return 2*np.sum(x*w*np.exp(-2j*np.pi*f*n/FS))/w.sum()
for name in ('mac','phone'):
    r,x=wavfile.read(D+name+'.wav')
    if x.ndim>1:x=x[:,0]
    if x.dtype.kind=='i':x=x.astype(float)/np.iinfo(x.dtype).max
    x=x.astype(float)
    z=int((x==0).sum())
    print('=====',name,r,len(x)/r,'s RMS %.1f dBFS peak %.1f, >100Hz RMS %.1f, zeros %d'%(db(np.std(x)),db(np.abs(x).max()),db(np.std(__import__('scipy.signal',fromlist=['x']).sosfilt(__import__('scipy.signal',fromlist=['x']).butter(4,60,'highpass',fs=r,output='sos'),x)[r:])),z))
    print('RMS per 3s',[round(db(np.std(x[i*3*r:(i+1)*3*r])),1) for i in range(10)])
    for lab,kw in (('default',{}),('min10',dict(min_prominence_db=10,max_tones=8))):
        t=find_tones(x,r,**kw)
        print(lab,[(round(q['frequency_hz'],2),round(q['magnitude_dbfs'],1),round(q['prominence_db'],1)) for q in t])
    for q in t:
        f=q['frequency_hz'];lv=[];fr=[];ph=[]
        for i in range(10):
            s=i*3*r;y=x[s:s+3*r]
            g=np.arange(f-1,f+1.001,0.02);m=np.array([abs(amp(y,h,s)) for h in g]);k=int(np.argmax(m))
            lv.append(db(m[k]));fr.append(g[k]);ph.append(np.angle(amp(y,f,s)))
        p=np.unwrap(ph);i=np.arange(10);res=p-np.polyval(np.polyfit(i,p,1),i)
        above=[]
        for W in (0.4,3.0):
            N=int(W*r);vals=[]
            for s in range(0,len(x)-N+1,N):
                y=x[s:s+N];sp=np.abs(np.fft.rfft((y-y.mean())*np.hanning(N),4*N));bh=r/(4*N)
                k=int(round(f/bh));tol=max(1,int(round(0.5/bh)))
                pk=sp[k-tol:k+tol+1].max()
                ex=int(np.ceil(2.0/W/bh))
                span=np.r_[sp[max(1,k-int(30/bh)):max(1,k-ex)],sp[k+ex:k+int(30/bh)]]
                vals.append(db(pk/np.median(span)))
            above.append(np.median(vals))
        print(' f %.2f lv %s spread %.1f | fr %s drift range %.2f | phase resid %.0f deg | above bg 0.4s %.1f 3s %.1f'%(f,[round(v) for v in lv],max(lv)-min(lv),[round(float(v),2) for v in fr],max(fr)-min(fr),np.degrees(np.std(res)),above[0],above[1]))
```

## Procedure
Record 30 s; find tones at 20 and 10 dB prominence; follow each peak over ten 3 s windows.

## Expected Failure Mode
No tone stands out enough to lock on to.

## Artifacts
- `runs/room_check/20261224-205128/` (on the Mac only)

## Results
Measured. No steady tone at 20 dB on either microphone. Levels of the two microphones cannot be
compared with each other.

| Peak | Where | Prominence | Above background, 3 s | Level spread over 3 s windows |
| --- | --- | --- | --- | --- |
| 100 Hz | phone | 19.6 dB | 9 dB | 4 dB, pitch steady to 0.2 Hz |
| 300 Hz | phone | 19.9 dB | 14 dB | 15 dB |
| 67 Hz | Mac | 18.6 dB | 11 dB | 8 dB |
| 100 Hz | Mac | 13.6 dB | 5 dB | 9 dB |

The 100 Hz hum was about 23 dB weaker at the Mac than in the quiet test earlier that evening.

## Decision
- `discard`: not usable as the noise.

## Conclusion
The room is too quiet for the test. A drop at the ears could show only a few dB before the tone is lost
in the microphones' own noise. That this is the limit is an estimate from the levels above.

## Next Step
A louder steady source, between 200 and 800 Hz, then check again.

## Notes
The phone was on the USB cable, so electrical hum in the phone is not ruled out for its 100 Hz.
