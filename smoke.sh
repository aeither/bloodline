#!/bin/sh
# Exercise the packaged CLI, including Blood, OpenGL and video encoding.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
"$root/bloodline" "$root" --name bloodline --seconds 3 --size 540
stream=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,nb_frames -of csv=p=0 city.mp4)
test "$stream" = "h264,540,540,90"
ffmpeg -v error -xerror -i city.mp4 -f null -
