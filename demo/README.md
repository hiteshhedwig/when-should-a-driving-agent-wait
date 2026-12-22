# One more look

[Watch the narrated story](one-more-look.mp4) · [Download the captions](one-more-look.srt)

The 1 minute 55 second film follows one driver through two possible endings to the same lane change. It opens and closes in the rear-view mirror. The cars and mirror are illustrations. The language models received written descriptions and numbers.

- **00:00** — In [track 23](../study/cases.csv), the last reading is two seconds old. If speeds stay constant, the gap at the end of the lane change is 22 m. If the other driver accelerates at 2 m/s² for those two seconds, the gap is 6 m. The 8 m minimum is a [simulation rule](../METHODS.md).
- **00:42** — A new reading can help, but waiting also costs time. The brief alternative ending uses acceleration of 1.5 m/s² on the same track. Waiting one second reduces the final gap from 10 m to 2.3 m.
- **00:54** — GPT-4.1 mini and Gemini 2.5 Flash-Lite each made decisions in 800 situations from 200 tracks. The example shows GPT changing its answer from MERGE to WAIT. Both prompts gave mean gaps for immediate and delayed merges. The second added the minimum and maximum for both options. The illustration focuses on the immediate merge. Changing an answer does not establish that it improved.
- **01:24** — The [exploratory breakdown](../exploratory/threshold.csv) uses the main prompt. Among 430 cases with enough room for every possible immediate merge, GPT requested a new reading 314 times with the means and 102 times with ranges added. Among the 253 cases that could go either way, neither model showed a clear gain in expected points. Gemini’s estimate was negative. The study measured points, not real-world safety.

To render the story from the saved narration, run `/usr/bin/python3 story.py` followed by `/usr/bin/python3 story_mix.py` in this directory. The drawing code uses the car artwork in `film.py`. The optional `story_voice.py` regenerates the voice paragraph by paragraph with the Kokoro setup documented below. Captions follow the recording independently of the voice generation.

## Earlier cut · Merge now or wait?

[Watch the 54-second MP4](merge-or-wait.mp4) with synthetic English narration and embedded captions. The standalone [SRT](captions.srt) is provided for editing. It is unnecessary to enable another caption track for playback.

- **00:00** — An illustrated constant-speed projection for [track 23](../study/cases.csv). Vehicle artwork and road geometry are schematic.
- **00:12** — The simulated gap at the end of an immediate merge. Increasing the possible acceleration during the stale observation period changes the preferred action under the [study's scoring rule](../METHODS.md).
- **00:27** — [Recorded decisions](../study/shift_cases.csv) from the two interval prompts on this track. These are separate prompts with the acceleration bound explicitly stated.
- **00:36** — The comparison switches to [mean gaps versus mean gaps plus ranges](../study/contrasts.csv) at the original acceleration bound. The groups refer to whether an immediate merge always, never, or sometimes meets the threshold under the assumed distribution.
- **00:47** — The 253 cases where either outcome is possible, drawn from 142 tracks. The [exploratory estimates](../exploratory/threshold.csv) use paired 95% bootstrap intervals over tracks. The GPT interval spans zero. Gemini's interval is negative for this prompt. An expected score is not a measure of crash frequency.

### Rebuild the earlier cut

From this folder, with FFmpeg, Lato, NumPy and Pycairo available, run the two commands below. The archived narration is sufficient for offline rendering. No paid model calls or credentials are used.

```sh
/usr/bin/python3 film.py
/usr/bin/python3 mix.py
```

The animation is drawn programmatically. The background audio is synthesized by mix.py. To regenerate the voice only, voice.py uses Kokoro ONNX 0.6.1, SoundFile and the af_heart voice. Supply [Kokoro v1.0 model files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) named kokoro.onnx and voices.bin under KOKORO_DIR. The timings and captions are tuned to the saved recording.
