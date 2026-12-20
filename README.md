# Peakline

Web prototype of a downhill snowboard racing game: six riders, kickers, rails, tricks, boost.
Plays in a phone or desktop browser. On iPhone, open the GitHub Pages link in Safari and
choose Share → Add to Home Screen to run it full screen.

Single-file build: `index.html` (Three.js r128 from jsDelivr). No build step.

Courses: **Pine Run**, **Glacier Gully** and **Summit Drop**, each with its own bends, steepness,
kickers, rails, three tree-lined shortcuts and time of day. The mountain is rebuilt when you switch.

Modes: **Cup** (three races, one per course; points 10/8/6/5/4/3, most points wins),
**Single race** (five computer rivals, Easy/Normal/Hard, optional catch-up) and **Time trial**
(race a ghost of your best run on that course, saved on the device).

Unlockables (Garage): outfits for podiums, race wins and cup results; boards for a Supernova,
beating your trial record, and winning on Hard. A gold banner with confetti marks a win, a new
trial record and a cup title.

Settings: rival difficulty, catch-up, graphics quality (Auto/High/Low), music, frame-rate counter.

Controls: left thumb drags to carve (spins/flips in the air), Jump holds to crouch and releases
to pop (hold in the air to grab), Boost spends meter earned from landed tricks.
Keyboard: arrows/WASD, Space, Shift, Esc.

## Golden hour edition (`realism` branch)

Same game and racing, with a more realistic look: a custom golden-hour sky with clouds and a
visible sun, glow (bloom), colour grading and vignette, photo-scanned rock on the mountains and
boulders, sharper peaks, snow-laden firs drawn in detail near the rider, valley mist, heavier
powder spray and long low-sun shadows. Photo textures are CC0 from Poly Haven (see
`tex/CREDITS.md`). The Low graphics setting turns off the glow and tree shadows. Camera setting: Action (low and close, default), Close, or Classic (the original far chase view).
