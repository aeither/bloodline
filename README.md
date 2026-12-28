# Bloodline

Turn a local Git repository into a 15-second film of a growing 3D city.

[![Blood's own Git history rendered as a city](preview.png)](https://github.com/anomalyco/blood/tree/339c55a01a3b1da9f54e72ed541ffbfc04a33a9f)

Every tracked path gets a building. Folders cluster into neighborhoods, taller towers represent more lines, and recent edits light up gold. This frame comes from [Blood itself](https://github.com/anomalyco/blood/tree/339c55a01a3b1da9f54e72ed541ffbfc04a33a9f), which ended this run at 7,795 files and 5,332 first-parent commits.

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
