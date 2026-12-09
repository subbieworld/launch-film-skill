#!/bin/zsh
# Join the parts in order and add the mix: ./join.sh <sound/mix.mp3> <renders/out.mp4>   (run in the project folder)
set -e; P=(part-argue-v7 part-rewind-v7 part-slop-v7 part-empty-v7 part-stamp-v7 part-chat-v9 part-suit-v9 part-search-v9 part-wall-v10 part-vibe-v12 part-tab2-v12 part-stash-v14 part-apps-v14 part-wash-v16 part-salon-v17 part-finale-v18)
I=(); F=""; L=""; n=0; for p in $P; do I+=(-i renders/$p.mp4); F+="[$n]settb=1/24[v$n];"; L+="[v$n]"; n=$((n+1)); done
ffmpeg -v error -y $I -i $1 -filter_complex "${F}${L}concat=n=$n:v=1,format=yuv420p[v]" -map "[v]" -map "${n}:a" -r 24 -threads 4 -c:v libx264 -crf 16 -preset fast -c:a aac -b:a 256k -movflags +faststart $2
