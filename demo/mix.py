"""Synthesize a quiet instrumental bed and mix it under the local voiceover."""
from film import duration,starts
import numpy as np
import wave,subprocess
sr=24000
buf=np.zeros(round(sr*duration))
def note(onset,length,midi,amp,rise,decay):
    start=int(onset*sr)
    x=buf[start:start+int(sr*length)]
    t=np.arange(len(x))/sr
    env=(1-np.exp(-t/rise))*np.exp(-t/decay)*np.clip((length-t)/.55,0,1)
    phase=2*np.pi*440*2**((midi-69)/12)*t
    x[:]+=amp*env*(np.sin(phase)+.15*np.sin(phase*2.001)+.1*np.sin(phase*1.004))
chords=[[38,50,57,61,64],[33,45,52,59,61],[35,47,54,57,62],[31,43,50,57,59]]
for k in range(14):
    chord=chords[k%4]
    for j,p in enumerate(chord): note(4*k+j*.078,5.7,p,.017 if not j else .008,.58,4.4)
    for j in [0,1,3,5,6]:
        note(k*4+j*.5,1.2,chord[[2,4,3,1][(k+j)%4]]+12,.008,.023,.31)
for a,p in [(0.02,78),(3.55,69),(8.56,76),(11.8,73),(20.6,66),(27.46,74),(30.43,69),(32.67,64),(36.5,66),(42.12,74),(47.3,71),(51,69)]:
    note(a,2.6,p,.031,.013,.57)
rng=np.random.RandomState(32)
x=np.arange(sr*6)/sr
roadnoise=np.convolve(rng.normal(0,1,len(x)),np.hanning(98)/300,'same')
buf[sr*3:sr*9]+=roadnoise*.14*np.sin(x*np.pi/6)**2
buf*=np.clip((np.arange(len(buf))[::-1])/sr/2,0,1)
with wave.open('bed.wav','wb') as w:
    w.setparams((1,2,sr,0,'NONE','NONE'))
    w.writeframes((np.clip(buf,-1,1)*32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i','silent.mp4','-i','narration.wav','-i','bed.wav','-filter_complex','[1:a]highpass=f=65[vo];[vo][2:a]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[a]','-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','144k','-movflags','+faststart','-metadata','title=Merge now or wait? | Driving under uncertainty','merge-or-wait.mp4'],check=True)
