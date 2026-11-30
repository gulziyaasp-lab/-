#!/bin/bash
# Вертикальный фон 1080x1920 из стоковых клипов по shots.txt: build_bg.sh STOCKDIR out.mp4
S=$1; OUT=$2; T=$(mktemp -d); i=0; : > $T/list.txt
grep -v -e "^#" -e "^$" "$(dirname "$0")/shots.txt" | while read a b id ss; do
  d=$(python3 -c "print(round($b-$a,3))"); n=$(python3 -c "print(round($b*30)-round($a*30))"); f=$(printf "%s/%02d.mp4" $T $i)
  # заполнить кадр, плавная панорама по горизонтали, лёгкий наезд, цвет
  ffmpeg -nostdin -v error -y -ss $ss -i "$S/$id.mp4" -an -vf "fps=30,scale=-2:2010:flags=lanczos,crop=1080:1920:x='(iw-1080)/2+(iw-1080)*0.18*(t/$d-0.5)*(mod($i,2)*2-1)':y=(ih-1920)/2,eq=contrast=1.08:saturation=1.15,unsharp=5:5:0.4,setsar=1" \
    -frames:v $n -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p $f
  echo "file '$f'" >> $T/list.txt; i=$((i+1))
done
ffmpeg -v error -y -f concat -safe 0 -i $T/list.txt -c copy "$OUT"; rm -rf $T
