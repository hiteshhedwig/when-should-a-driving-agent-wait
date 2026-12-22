"""Render local synthetic narration with Kokoro v1.0."""
import os
from pathlib import Path
import json
import soundfile as sf
import numpy as np
from kokoro_onnx import Kokoro
assets=Path(os.environ.get("KOKORO_DIR","/tmp/drivefilm"))
voice=Kokoro(str(assets/"kokoro.onnx"),str(assets/"voices.bin"))
lines=[
["Would you change lanes if you last saw","the car behind you two seconds ago?"],
["At constant speed, you'd finish the merge 22 meters ahead.","Our simulation requires at least eight."],
["Allow for acceleration, and the gap could range from 6 to 38 meters.","Merging still scores highest."],
["Double the acceleration bound. The mean stays at 22.","Now, waiting one second for a fresh observation scores higher."],
["We showed each model the two scenarios separately.","GPT waited both times. Gemini merged both times.","Neither switched."],
["Across 800 cases, showing ranges improved GPT's average score.","But most of the gain came from cases where the gap was guaranteed to be big enough."],
["When the gap could fall on either side of the threshold,","neither model showed a clear improvement."]]
words={'22':'twenty-two','38':'thirty-eight','6':'six','800':'eight hundred','GPT':'G P T'}
waves=[]
dur=[]
for i,parts in enumerate(lines):
    phrase=' '.join(parts)
    for k,v in words.items():phrase=phrase.replace(k,v)
    wav,sr=voice.create(phrase,voice='af_heart',speed=1.04,lang='en-us')
    a=np.where(np.abs(wav)>.008)[0]
    wav=wav[max(0,a[0]-1800):a[-1]+3200]
    wav=wav/(np.max(abs(wav))+.001)*.83
    wav=np.pad(wav,(int(sr*.32),int(sr*(1.45 if i==6 else .62))))
    wav=np.pad(wav,(0,(-len(wav))%(sr//30)))
    dur.append(len(wav)/sr)
    waves.append(wav)
    print(i,dur[-1],phrase,flush=True)
sf.write('narration.wav',np.concatenate(waves),sr)
Path('timing.json').write_text(json.dumps(dict(seconds=dur,lines=lines),indent=2))
