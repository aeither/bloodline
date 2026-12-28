# Bloodline

Turn Git history into a 3D city. One tower per file. Every edit lights up the skyline.

[![Blood's own Git history rendered as a city](preview.png)](https://github.com/anomalyco/blood/tree/339c55a01a3b1da9f54e72ed541ffbfc04a33a9f)

Every tracked path gets a building. Folders cluster into neighborhoods, taller towers represent more lines, and recent edits flash white in the benchmark film or gold in the original style. This frame comes from [Blood itself](https://github.com/anomalyco/blood/tree/339c55a01a3b1da9f54e72ed541ffbfc04a33a9f), which ended this run at 7,795 files and 5,332 first-parent commits.

## Make a film

Tested on Apple Silicon macOS. Install [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), recent Git with `--no-lazy-fetch`, [uv](https://docs.astral.sh/uv/), and FFmpeg with libx264. Put the executables on PATH. The renderer needs a local OpenGL 3.3 context.

```sh
git clone https://github.com/aeither/bloodline.git
cd bloodline
./bloodline /path/to/your/repo -o skyline.mp4
```

The first run downloads Python dependencies via uv. Use a complete local clone with commits. The default output is `city.mp4` in the current directory. Existing files are never overwritten. The default is a silent square H.264 MP4 at 1080p and 30 fps. For a faster preview or a custom title, try

```sh
./bloodline . --name aeither/bloodline --seconds 6 --size 540 -o preview.mp4
```

Durations range from 3 to 60 whole seconds. Square sizes are 540, 720, 1080 and 1440. The video includes the repository folder name by default, dates and counts. Use a short public label with `--name` before sharing a private project.

## Benchmark the Blood engine

The [Blood](city/main.blood) executable in the preview weighed **269,203 bytes**. It replayed 5,332 first-parent commits and assigned building lots in **36.6 ms** on an Apple M2 Pro running macOS with Blood 0.0.25.

The [benchmark](benchmark.py) times 25 fresh processes after one warm-up and reports the median. Each run reads the same 3,683,110-byte Git log from stdin and writes a 587,192-byte timeline to stdout. The benchmark checks that all outputs match. Compilation, Git extraction, GPU rendering, captions and video encoding are excluded. The size is for the native executable alone. The film also requires the dependencies above.

To measure your own checkout and make the red film with your results, run

```sh
./bloodline /path/to/your/repo --benchmark --seconds 12 -o red.mp4
```

To repeat the engine measurement without rendering, use a fresh copy of the demo repository at the same revision. Results will vary with the hardware, toolchain and Git settings.

```sh
git clone https://github.com/anomalyco/blood.git blood-demo
git -C blood-demo checkout --detach 339c55a01a3b1da9f54e72ed541ffbfc04a33a9f
uv run --python 3.12 python benchmark.py blood-demo
```

## How it works

1. Git supplies raw changes and line deltas along the first-parent history of HEAD. Working tree changes stay out of the film.
2. [Blood](city/main.blood) reconstructs file sizes, handles deletions and maps sorted paths onto a Hilbert curve. A path keeps its lot through the entire film.
3. Python and ModernGL animate instanced towers with GLSL shaders. Pillow draws the captions. FFmpeg encodes frames as they arrive.

The film opens on the final city, then rewinds. Time follows file changes, so a large import unfolds across many frames. Dates are commit dates. Renames appear as removal and creation. Heights use a capped logarithmic scale. Binary files have no line deltas and typically appear as low buildings. Colors repeat across top-level folders. The full log and timeline fit in memory for the demo, but large histories may require significant RAM.

## Checks

```sh
(cd city && blood check && blood test && blood lint)
uv run --python 3.12 python -m unittest
./smoke.sh  # requires a Git checkout and ffprobe alongside FFmpeg
```

[MIT](LICENSE)
