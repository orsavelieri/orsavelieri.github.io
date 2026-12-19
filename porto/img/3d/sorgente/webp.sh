#!/bin/zsh
# uso: webp.sh <dir_png> <dir_dest>
SRC=$1; DST=$2; mkdir -p "$DST"
for f in $SRC/*.png; do
  n=$(basename $f .png)
  q=80
  if [[ $n == porto_* ]]; then
    cwebp -quiet -q $q -m 6 -sharp_yuv "$f" -o "$DST/$n.webp"
    while [ $(stat -f%z "$DST/$n.webp") -gt 350000 ] && [ $q -gt 50 ]; do q=$((q-5)); cwebp -quiet -q $q -m 6 -sharp_yuv "$f" -o "$DST/$n.webp"; done
  else
    cwebp -quiet -q $q -alpha_q 90 -m 6 -sharp_yuv "$f" -o "$DST/$n.webp"
    while [ $(stat -f%z "$DST/$n.webp") -gt 150000 ] && [ $q -gt 50 ]; do q=$((q-5)); cwebp -quiet -q $q -alpha_q 85 -m 6 -sharp_yuv "$f" -o "$DST/$n.webp"; done
  fi
  echo "$n q=$q $(stat -f%z "$DST/$n.webp")"
done
