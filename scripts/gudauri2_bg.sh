#!/bin/bash
# Cuts vertical 720x1280 background frames from Mixkit stock clips.
# Usage: gudauri2_bg.sh STOCKDIR OUTDIR
S=$1; O=$2; mkdir -p "$O"
shot() { # id src_start t0 t1
  local f="$S/hd/$1.mp4"; [ -f "$f" ] || f="$S/$1.mp4"
  local start=$(python3 -c "print(round($3*30))"); local n=$(python3 -c "print(round($4*30)-round($3*30))")
  ffmpeg -v error -y -ss $2 -i "$f" -frames:v $n -start_number $start \
    -vf "fps=30,scale=-2:1280:flags=lanczos,crop=720:1280,eq=contrast=1.07:saturation=1.15,unsharp=5:5:0.5" "$O/%04d.png"
}
shot 51689 2 0 2.0
shot 28844 8 2.0 4.5
shot 30344 4 4.5 6.5
shot 3380 1 6.5 8.0
shot 24669 6 14 15.5
shot 30937 5 15.5 17
shot 27011 6 17 19
shot 6755 2 19 20
shot 22734 3 20 21
shot 22743 2 21 22
shot 45977 1 22 23
shot 42718 1.5 23 24
shot 51531 2 24 26.5
shot 28375 12 26.5 30
