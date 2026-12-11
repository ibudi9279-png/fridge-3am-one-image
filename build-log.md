# Build log — One Image: The Fridge at 3 A.M.

Competition: u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d
Gate: /output/entry.png a whole PNG/JPEG, <= 1 MiB, <= 1024x1024.
Kit downloaded from https://make.fun/c/<slug>/kit; every file sha256
verified against kit.json (including cli/makefun.mjs); kit.json hash
matches the API manifest. Repo must be created after the competition
opened (2026-12-11T06:42:12Z); OSI license required.

## Candidate scenes considered
1. Leftovers holding a secret meeting around a table.
2. Milk carton standing guard with a spoon spear.
3. Cake with a slice missing, whistling innocently.
4. Pickles playing poker in their jar.
5. Eggs asleep in the carton, one eye open.
6. Cheese sunbathing under the fridge bulb.
7. Ketchup bottle DJing for dancing fries.
8. Carrots doing limbo under a celery stick.
9. Yogurt cups in a spa, cucumber slices on eyes.
10. Broccoli dressed as a Christmas tree.

Chosen: 1 as the focal story, with 2 and 3 on the top shelf and the
crisper drawer asleep below — three concrete beats, one frame, readable
at thumbnail size, almost no text (MILK label, clock at 3:00, one SHH!).

## Build
- main.py: Python standard library only (no PIL assumed in the grader
  sandbox). Flat cartoon shapes into a pixel buffer at 2x supersampling,
  box-downscaled, PNG encoded via zlib/struct. Deterministic.
- Guards exit 1 if the image would exceed 1024x1024 or 1 MiB.

## Revisions after viewing renders
- v1: SHH! bubble clipped by the pizza crust; chairman's round emblem
  read as a screaming mouth; flip-chart hidden behind the drumstick;
  Zzz crossed the shelf; cake slice protruded like a flag.
- v2: bubble redrawn over the crust and widened, emblem shrunk to a
  diamond, chart replaced by a raised gavel, Zzz moved inside the
  drawer, cake slice cut and pulled away from the cake, MILK label
  shrunk clear of the guard's arm. Joke verified visually each round.

## Tests
- Two runs to separate output dirs: byte-identical PNGs.
- 1024x1024, ~50 KB (gate: <=1024x1024, <=1 MiB) — passes.
- Negative test: forcing W>1024 makes the guard exit 1.
