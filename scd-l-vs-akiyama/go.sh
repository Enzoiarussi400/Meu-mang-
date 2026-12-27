cd /tmp/claude-0/s/093883453277/scratchpad/ak; rm -f part_*.mkv
seq 0 96 1535 | xargs -P4 -I{} sh -c 'python3 render.py {} $(({}+96))' || { echo FALHOU; exit 1; }
ls part_*.mkv | sed "s#.*#file '&'#" > l.txt
ffmpeg -v error -y -f concat -safe 0 -i l.txt -i v4.mp4 -loop 1 -i /home/user/Meu-mang-/scd-ayanokoji-vs-l/wm.png -filter_complex "[2]format=rgba,colorchannelmixer=aa=0.85[w];[0][w]overlay=0:1246:shortest=1:enable='between(t,1.2,24.9)',format=yuv420p[v];[1:a]atrim=0:25.6,volume=-1.2dB,afade=t=out:st=24.8:d=0.8[a]" -map "[v]" -map "[a]" -t 25.6 -c:v libx264 -preset fast -crf 20 -maxrate 15M -bufsize 26M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -movflags +faststart L_vs_akiyama.mp4 && echo PRONTO
