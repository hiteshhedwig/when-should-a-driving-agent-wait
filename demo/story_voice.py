"""Record each paragraph in one pass, independently of the subtitle breaks."""
import os
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

script = """Would you change lanes based on what you saw in your mirror two seconds ago? Imagine you're driving the green car. You glance in your mirror and see that orange car way back there, so you look ahead and put on your turn signal.

Now, if both cars keep going at their current speeds, by the time you finish changing lanes, you'll have twenty-two meters of space behind you. That's plenty of room in our simulation, where we set the minimum gap at eight meters.

But let's go back to the moment you checked your mirror. What if, just as you looked away, the other driver stepped on the gas? You'd remember seeing exactly the same thing, only now, you'd finish changing lanes with just six meters to spare.

So why not take another look? Well, in our simulation, that takes a second. You could spot the other car speeding up and stay in your lane, but while you're waiting, a gap you could have used might slip away.

So we gave two language models the numbers from eight hundred situations like this. They could change lanes, wait for a fresh reading, or stay put. We rewarded successful lane changes, charged a little for waiting, and gave a big penalty for getting too close.

In the example you just saw, when we told G P T the average gap was twenty-two meters, it chose to move over. When we added that the gap could be as small as six meters, it decided to wait.

And across all eight hundred situations, G P T did score higher when we included the range. But here's where most of the gain came from. When there was always enough room, it went from double checking nearly three times out of four, to less than once in four.

And in the close calls, like the one with the orange car, we couldn't show that either model scored better. That's the puzzle we're left with. How can we teach a driving system to tell when one more look is worth the wait?"""
if __name__ == '__main__':
    assets=Path(os.environ.get("KOKORO_DIR","/tmp/drivefilm"))
    k=Kokoro(str(assets/'kokoro.onnx'),str(assets/'voices.bin'))
    print('has timings',k.has_timings,flush=True)
    rate=24000
    waves=[np.zeros(round(rate*.24))]
    for i,paragraph in enumerate(script.split('\n\n')):
        wav,sr=k.create(paragraph,voice='af_heart',speed=1.035,lang='en-us')
        assert sr==rate
        a=np.where(np.abs(wav)>.006)[0]
        wav=wav[max(0,a[0]-1800):a[-1]+2400]
        wav=wav*(.84/np.max(abs(wav)))
        print(i,round(sum(map(len,waves))/rate,3),round(len(wav)/rate,3),flush=True)
        waves.extend([wav,np.zeros(round(rate*(.23 if i!=7 else 1.95)))])
    wav=np.concatenate(waves)
    sf.write('story_voice.wav',np.pad(wav,(0,(-len(wav))%(rate//30))),rate)
