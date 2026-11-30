#!/bin/bash
# Озвучка (voice.wav) + музыка (music_beat.wav), музыка приглушается под голос -> mix.wav
cd "$(dirname "$0")"; T=$(mktemp -d)
ffmpeg -v error -y -i voice.wav -af "highpass=f=80,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-14:TP=-1.5,aresample=44100" $T/vo.wav
ffmpeg -v error -y -i $T/vo.wav -i music_beat.wav -filter_complex "[0:a]asplit[vo][sc];[1:a]volume=0.5,aresample=44100[m];[m][sc]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=300[md];[vo][md]amix=inputs=2:duration=longest:normalize=0[a]" -map "[a]" mix.wav
rm -rf $T
