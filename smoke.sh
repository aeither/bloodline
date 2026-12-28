#!/bin/sh
# Exercise both cuts, including Blood, OpenGL and video encoding.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
check_film() {
    movie=$1
    stream=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,nb_frames -of csv=p=0 "$movie")
    test "$stream" = "h264,540,540,90"
    ffmpeg -v error -xerror -i "$movie" -f null -
}
"$root/bloodline" "$root" --name bloodline --seconds 3 --size 540
check_film city.mp4
"$root/bloodline" "$root" --benchmark --seconds 3 --size 540 -o red.mp4
check_film red.mp4
