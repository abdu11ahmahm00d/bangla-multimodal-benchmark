# The product showcase take

`showcase-out/showcase.mp4` is one continuous take of somebody using the reader
UI: they choose a page photo, run it, and read which page it is, how the reading
went, and the text itself. There are no title cards, no captions and no
narration - the app is the whole video.

    1920x1080, 30 fps, 44.5s, H.264 + AAC, ~2.5 MB

## How it was made

Not a mock-up and not a slideshow: Chromium drives the live Flask page against
the live `llama-server`, and every frame is the browser's own compositor
output.

| piece | what it does |
| --- | --- |
| `record-showcase.mjs` | the driver: chooses the fixture photo, runs the page, walks the page card, status and transcription, captures the compositor frame by frame, and timestamps every click and the reading transition |
| `showcase-overlay.js` | injected before the app's own scripts: the drawn cursor, the click ripple, and the crossfade when the reading appears |
| `showcase-audio.py` | turns the event log into a sound track - a mouse click per press, a whoosh on the reading, and a quiet ambient bed underneath |
| `build-showcase.ps1` | starts the engine and the app, records, builds the sound, encodes, muxes, extracts the poster |

Three decisions did most of the work:

**The cursor is drawn, not captured.** A browser screencast does not include the
OS pointer, so the overlay draws an arrow and eases it toward the commanded
point with a spring, plus a couple of pixels of tremor and a ripple on press.
The real pointer still moves along the same path so hover states stay in step.

**The reader is the only view.** There is no reference box and no research
panel to paste into or open, so the take is shorter and reads like a tool being
used rather than an instrument being inspected.

**The shell is zoomed, not the frame.** The app centres its layout in a 1240 px
shell, so a 1920 px frame would leave wide empty margins. The overlay scales
`.shell` to `APP_ZOOM = 1.4`, which lays the page out for a narrower window and
renders it at full resolution.

## Re-recording it

    powershell -NoProfile -ExecutionPolicy Bypass -File webui\showcase\build-showcase.ps1 -OutDir D:\showcase-out

The engine and the app have to run on the same machine as the recording. The
script clears ports 18090 and 8085, starts `llama-server` on 8085 and Flask on
18090, and waits for both health endpoints before the browser opens. Port 8090
is left alone - another tool owns it.

`MOCK_ENGINE` is removed from the environment on purpose: with it set the app
fabricates a 100 % run, and the take would be a lie.

## Two things worth knowing if you re-record

- **Encode after, not during.** Piping frames straight into ffmpeg while
  recording puts the encoder on the critical path; at 1080p it cannot keep up
  with the browser, so the picture drifts behind the sound. The frames go to
  disk and are encoded afterwards - the capture stays locked to real time.
- **The report takes ~24 s.** The run is a real 4B multimodal model on a local
  GPU; the 24 s hold is the model generating, not a staged pause. Budget for
  it, and do not shorten it.

## What went wrong, and what fixed it

The pacer in `record-showcase.mjs` carries the fixes from the reference take:

- **Wipe frames before `t0`.** Deleting thousands of files after
  `startScreencast` puts the pacer behind on its first tick.
- **Never busy-spin.** A negative wait drops the deficit and always awaits at
  least 1 ms, so the pacer cannot starve the driver.
- **Repeat, don't drop.** One JPEG is written per 1/30 s of wall-clock time.
  When the loop oversleeps and a slot has no new compositor frame, the last
  frame is written again, so a flat 30 fps encode keeps the picture locked to
  real time. The measured take ran 1336 frames over 44.5 s and encoded to
  44.5 s - no drift.

## Verifying a take without eyes

- **Rate and drift.** `ffprobe` the output: 1336 frames over 44.5 s is 30.0 fps
  against a wanted 30, and the encoded duration matches the take exactly.
- **Audio alignment.** Extract the encoded audio envelope, find each click's
  peak, and compare it with the nearest `click` event. Measured: both clicks
  within **1.4 ms** (target median ~25 ms, p90 ~35 ms).
- **Contact sheet.** One image of the whole take shows the pace and any blank
  or broken frame: empty state, photo chosen, the run, page card, status,
  transcription. Do not use it to verify shot order; extract single frames at
  known timestamps for that.
- **Poster frame.** `poster.jpg` is the frame at 33.5 s, with the page card,
  the plain status and the start of the transcription on screen.

None of that is taste. The holds still need a human to watch it.
