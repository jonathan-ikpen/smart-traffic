# System Controls

## Presets
Pick one to auto-tune the app. Accuracy = best counts (slower), Balanced = middle, Fast = quicker but less precise.
- Accuracy — Sets the app to prioritize correct counts (low frame-skip, full detect scale, stricter IoU, longer ID hold). Use when you want best accuracy.
- Balanced — Middle ground for reasonable speed and accuracy. Good default.
- Fast — Faster processing (higher frame-skip, smaller detect scale, looser IoU). Use for demos or on weak hardware.

## Image Controls
- Select Image — Pick an image file to run detection on.
- Run Detection — Run the detector on the selected image and show the annotated result and a per-class count summary.
- Quit — Close the app.

## Video Controls
- Select Video — Choose a video file to process or analyze.
- Start Video / Pause Video — Start or pause real‑time processing of the chosen video. When running, the tracker keeps track of unique vehicles.
- Stop Video — Stop video processing and release the video file.

## Performance controls
- Frame skip — Only run detection every Nth frame (e.g., skip=2 means run detection every 2nd frame). Higher skip → less work, lower CPU use and fewer detection updates (faster, but less detail); lower skip → smoother, more frequent detection.
- Detect scale (%) — Resize (shrink) frames before detection (e.g., 50% halves dimensions). Lower percent → faster but less detail; higher percent → more accurate but slower.

## Tracker / Advanced controls
- IoU threshold (slider) — Determines and controls how strictly the tracker decides that a detection in the new frame is the same vehicle as one seen earlier, more like how strictly the tracker decides "this is the same vehicle" between frames. Lower = lenient or easier to match (may merge close vehicles). Higher = stricter (less merging, but can split a single wobbling detection).
- Max missed — How many frames the tracker will wait before forgetting a tracked vehicle when it disappears. Lower = forget fast (can split IDs); higher = hold longer through occlusions.
- Show boxes (checkbox) — Toggle drawing the green bounding boxes and ID labels on the image/video. Helpful for visual verification; On → see boxes; Off → gives a cleaner view.

## Actions
- Save Summary — Export or Save the aggregated unique counts (the final totals) to a text file you choose.
- Clear Counts — Reset the tracker’s memory and aggregated unique counts to start fresh without restarting the app.
- Clear Input — Stop any running video, clear the selected image/video and preview panes so you can choose new input.

## Status displays
- FPS — Shows how many frames per second the app is processing (higher is faster). Use this to judge performance: higher is faster.
- Active — Number of vehicles currently being tracked in the current frame (a live count).
- Aggregated — Running total of unique vehicles seen so far (by class). This is the unique-count result you will typically save or report.
- Summary label — Short live text showing current frame counts, selected file names, save/clear messages, or the final aggregated summary.

##
# Quick one‑line cheat sheet
- Presets: Accuracy / Balanced / Fast — pick a preset to tune many knobs at once.
- Frame skip: bigger = faster but fewer detections.
- Detect scale: smaller % = faster but less detail.
- IoU: lower = easier matching, higher = stricter matching.
- Max‑missed: how long to keep an ID when it disappears.
- Show boxes: toggle visual boxes/IDs.
- Save Summary: export unique counts.
- Clear Counts: reset totals.
- Clear Input: stop video + clear previews.
- FPS / Active / Aggregated: performance, live count, and unique totals.

##

## Quick Recommendations (Preset)
- Accuracy (counting exact unique vehicles in crowded scenes):
IoU = 0.4 – 0.6, Max‑missed = higher (40–60), Show boxes = on, Frame skip = 1, Detect scale = 100%

- Balanced (default):
IoU = ~0.3, Max‑missed = ~30, Show boxes = on/off as you prefer, Frame skip = 2, Detect scale = 75%

- Fast / Demo:
IoU = ~0.25, Max‑missed = ~15, Show boxes = off (if you want less visual clutter), Frame skip = 4, Detect scale = 50%

##

## Recommended settings (try each and see)

- Balanced faster: Frame skip = 2, Detect scale = 75%, Show boxes = on
- Fast (demo): Frame skip = 4, Detect scale = 50%, Show boxes = off
- Very fast (low detail): Frame skip = 6, Detect scale = 25%, Show boxes = off
- How to measure if it worked

Watch the FPS display in the app — higher is faster. Also watch Active and Aggregated to confirm counts still look reasonable.
Change one knob at a time to see its effect.


##

## Simple Explanations
### Frame Skip — simple explanation
What it does (plain): only looks for cars every N frames instead of every single video frame.
Analogy: imagine watching a road and taking a photo every Nth second instead of recording continuously. If N is 1 you take every photo; if N is 3 you take one photo out of every three.

Why you’d use it: it makes the program faster and uses less computer power.
What you lose: very quick cars or things that appear between photos can be missed.

Quick example: “We only check every 2nd or 3rd frame so the program runs smoothly — we may miss very brief events, but we still count most vehicles.”

### Detect Scale — simple explanation
What it does (plain): shrinks the video image before looking for vehicles.
Analogy: instead of examining a large poster closely, you look at a smaller printed photo of it. It’s faster, but tiny details get blurred.

Why you’d use it: smaller images are much faster to scan.
What you lose: very small or distant vehicles become harder to see and may be missed.

Quick example: “We shrink the video to speed up detection — good for overall counts, but not for tiny distant bikes.”

### IoU threshold (slider)
Plain analogy: imagine two sticky notes on a photo — IoU measures how much the notes overlap. The IoU threshold says “how much overlap is enough to call these the same object.”

What it does: when the tracker compares a new detection to an existing tracked object it asks “do these boxes overlap enough?” If yes, it treats them as the same vehicle (keeps the same ID).

Lower value (closer to 0.1): easier to match — the tracker will more readily treat slightly different boxes as the same vehicle. Good when boxes wobble but risk of merging different nearby vehicles.

Higher value (closer to 1.0): stricter — only very similar boxes are matched. Good when vehicles are close together and you don’t want them merged, but a single vehicle that shifts a lot may be counted twice.
Recommendation: Balanced ~0.3–0.5. Use 0.25 for noisy detections (fast mode), 0.5+ if many vehicles are close together (accuracy mode).

### Max‑missed
Plain analogy: if you briefly lose sight of someone in a crowd, you can wait a few seconds before saying they’re gone. Max‑missed is how many frames the tracker will wait before giving up on a tracked vehicle.

What it does: if a tracked vehicle disappears (occluded or missed by detector), the tracker will keep its ID alive for this many frames. If it stays missing longer, the ID is removed.

Lower number: forgets vehicles quickly → reduces false long-term counts but can split the same vehicle into two IDs if detection is briefly lost.

Higher number: holds on longer → keeps identity through short occlusions but may keep IDs for objects that left the scene.

Recommendation: 15–60 frames depending on video FPS and traffic density. Balanced uses ~30.

### Show boxes (checkbox)
Plain explanation: toggles drawing of the green boxes and ID labels on the video/image.

What it does: when on, you see rectangles and labels (e.g., car-3) so you can visually verify tracking; when off, the UI shows only counts (less clutter).

Why use it: turn on to debug or demonstrate; turn off to get a cleaner view or slightly reduce drawing overhead.

### Save Summary (button)
Plain explanation: saves the current aggregated (unique) vehicle counts to a text file you choose.
What it does: writes a simple file listing how many unique cars, buses, bikes, etc., were observed. Useful for reports or later analysis.

### Clear Counts (button)
Plain explanation: resets the tracker’s memory of all previously seen vehicles.

What it does: sets aggregated counts back to zero and creates a fresh tracking session. Use this when you want to start a new measurement without restarting the app.

### FPS / Active / Aggregated (status displays)
#### FPS (Frames Per Second)
Plain: how fast the app is processing frames (higher = smoother/more real‑time).
Practical: tells you if you should slow detection (increase frame skip or shrink detect scale) to save CPU.

#### Active
Plain: the number of vehicles the tracker currently sees in the video frame.
Practical: useful to watch live congestion; this updates as vehicles enter/leave the frame.

#### Aggregated
Plain: the running total of unique vehicles seen so far (per class). This is the “unique count” you care about after the video finishes.
Practical: the final aggregated numbers are what you’d use for traffic statistics.

### Combined, in one sentence
Frame Skip decides how often we check; Detect Scale decides how big the picture is when we check — fewer checks and smaller pictures = faster, but less detail and possibly missed vehicles.