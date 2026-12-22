"""Add a continuous, quiet score and road ambience under the narration."""
from story import tempo,duration
import numpy as np
import wave,subprocess
sr=24000
bed=np.zeros(round(sr*duration))
def note(start,length,pitch,amp,attack,decay):
    idx=int(start*sr)
    seg=bed[idx:idx+int(length*sr)]
    t=np.arange(len(seg))/sr
    v=2*np.pi*440*2**((pitch-69)/12)*t
    env=(1-np.exp(-t/attack))*np.exp(-t/decay)*np.clip((length-t)/.57,0,1)
    seg[:]+=amp*env*(np.sin(v)+.14*np.sin(v*2.001)+.14*np.sin(v*1.003))
chords=[[38,50,57,61,64],[33,45,52,59,61],[35,47,54,57,62],[31,43,50,57,59],
        [40,47,55,59,62],[35,47,54,57,62],[31,43,50,57,59],[33,45,52,59,61]]
for k in range(25):
    chord=chords[k%8]
    for i,pitch in enumerate(chord):note(k*4.58+i*.092,6.2,pitch,.012 if not i else .006,.54,4.45)
    for i,j in enumerate([[0,3,4,6],[1,3,5],[0,1,4,5],[0,2,3]][k%4]):
        note(k*4.58+j*.5725,2.65,chord[[2,4,3,1][i]]+12,.009,.05,.62)
for t,p in [(0,76),(1.1,73),(7.6,69),(17.65,76),(25.75,66),(27.35,69),(37.72,64),(43.25,71),(66.28,73),(76.58,69),(99.58,76),(101.12,73),(104.45,74)]:
    note(t/tempo,3.8,p,.016,.023,.85)
rng=np.random.RandomState(21)
tt=np.arange(len(bed))/sr
road=np.convolve(rng.normal(size=len(tt)),np.hanning(98)/300,mode='same')
bed+=road*(.087+.023*np.sin(tt*1.72))
for when in [25.86,39.3,46.28,98.7]:
    bed+=road*.21*np.exp(-((tt-when/tempo)/.54)**2)
for when in [10.92,11.70,12.48,13.26,14.04,31.2,31.98,32.76,33.54,34.32]:
    for off,freq in [(0,980),(.41,680)]:
        i=round((when+off)/tempo*sr)
        q=np.arange(1300)/sr
        bed[i:i+len(q)]+=.028*(np.sin(2*np.pi*freq*q)+.4*rng.normal(size=len(q)))*np.exp(-150*q)
bed*=np.clip((duration-tt)/2.1,0,1)*np.clip(tt/.38,0,1)
with wave.open('story_bed.wav','wb') as w:
    w.setparams((1,2,sr,0,'NONE','NONE'))
    w.writeframes((np.clip(bed,-1,1)*32767).astype('<i2').tobytes())
graph=f'[1:a]highpass=f=65,atempo={tempo},apad,atrim=duration={duration}[vo];[vo][2:a]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[a]'
subprocess.run(['ffmpeg','-v','error','-y','-i','story_silent.mp4','-i','story_voice.wav','-i','story_bed.wav','-filter_complex',graph,'-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart','-metadata','title=One more look | Would you change lanes?','one-more-look.mp4'],check=True)
