cd /tmp/claude-0/s/093883453277/scratchpad; N=1896; rm -f w/part_*
seq 0 158 $((N-1)) | xargs -P4 -I{} sh -c 'e=$(({}+158)); [ $e -gt 1896 ] && e=1896; python3 render3.py {} $e' || exit 1
ls w/part_*.mkv | sed "s#.*/#file '#;s#\$#'#" > w/l.txt
ffmpeg -v error -y -f concat -safe 0 -i w/l.txt -i w/v84.mp4 -map 0:v -map 1:a -af "atrim=0:31.36,afade=t=out:st=31.0:d=0.36,apad" -t 31.6 -c:v libx264 -preset fast -crf 21 -maxrate 15M -bufsize 26M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -movflags +faststart ayanokoji_vs_L_v3.mp4 && ls -la ayanokoji_vs_L_v3.mp4
