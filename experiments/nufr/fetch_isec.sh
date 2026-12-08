#!/bin/bash
# fetch_isec.sh <list> <dir>: the ISEC sequence of NUFR-M3F (Kaveti et al., CASE 2023), one source bag at a time:
# download with rclone (a Google Drive remote, the dataset's folder by its id), keep the LiDAR and the three IMUs
# in a zstd-compressed ROS 2 piece (<dir>/isec_pieces/<bag>.mcap) and delete the source bag (11 GB each, 54 of
# them; the pieces add up to 40 GB). <list>: lines "<bytes> <path>" as `rclone lsl` gives them (isec_files.txt).
# A piece that exists is skipped, so the script can be rerun. One download and one conversion at a time; a
# download starts only with 24 GB free. Log: <dir>/fetch_isec.log (ends with ALL_DONE).
#   RCLONE_REMOTE (default gdrive:), ROSBAGS_CONVERT (default rosbags-convert: pip install rosbags)
set -uo pipefail
LIST=${1:?list of "<bytes> <path>"}; N=${2:?output dir}
ID=1Ga-fHoi3LFw0a25dUwJsKGJ12bB-HEwp  # the ISEC folder the dataset's page links
REMOTE=${RCLONE_REMOTE:-gdrive:}
CONV=${ROSBAGS_CONVERT:-rosbags-convert}
P=$N/isec_pieces; TMP=$N/isec_tmp; LOG=$N/fetch_isec.log
TOPICS="/ouster/points /ouster/imu /imu/imu_uncompensated /imu/imu_compensated /zed2i/zed_node/imu/data_raw"
mkdir -p "$P" "$TMP"
say() { echo "$(date +%F_%T) $*" >> "$LOG"; }
convert() {  # <source bag> <name>
  rm -rf "${TMP:?}/$2.conv"
  if nice -n 19 "$CONV" --src "$1" --dst "$TMP/$2.conv" --dst-storage mcap --compress zstd \
       --compress-mode storage --include-topic $TOPICS < /dev/null >> "$LOG" 2>&1 \
     && [ -s "$TMP/$2.conv/$2.conv.mcap" ]; then
    mv "$TMP/$2.conv/$2.conv.mcap" "$P/$2.mcap" && rm -rf "${TMP:?}/$2.conv" "${TMP:?}/$2.bag"
    say "OK $2 ($(stat -c %s "$P/$2.mcap") bytes)"
  else
    say "CONVERT FAILED $2 (source kept)"
  fi
}
cpid=
for pass in 1 2 3 4 5 6 7 8 9 10 11 12; do
  while read -r size path; do
    case "$path" in *.bag) ;; *) continue ;; esac
    base=$(basename "$path" .bag)
    [ -s "$P/$base.mcap" ] && continue
    while :; do
      free=$(df --output=avail -BG "$P" | tail -1 | tr -dc 0-9)
      [ "$free" -ge 24 ] && break
      if [ -n "$cpid" ] && kill -0 "$cpid" 2> /dev/null; then
        wait "$cpid"
      else
        say "DISK LOW: ${free} GB free, stopping"; exit 3
      fi
    done
    if [ ! -s "$TMP/$base.bag" ] || [ "$(stat -c %s "$TMP/$base.bag")" != "$size" ]; then
      rm -f "${TMP:?}/$base.bag"
      t0=$(date +%s)
      nice -n 19 rclone copyto "$REMOTE$path" "$TMP/$base.bag" --drive-root-folder-id "$ID" --retries 3 \
        --low-level-retries 10 --stats 0 < /dev/null >> "$LOG" 2>&1
      if [ ! -s "$TMP/$base.bag" ] || [ "$(stat -c %s "$TMP/$base.bag")" != "$size" ]; then
        say "DOWNLOAD FAILED $base (pass $pass)"; rm -f "${TMP:?}/$base.bag"; sleep 120; continue
      fi
      say "downloaded $base in $(( $(date +%s) - t0 )) s"
    fi
    [ -n "$cpid" ] && wait "$cpid"
    convert "$TMP/$base.bag" "$base" & cpid=$!
  done < "$LIST"
  [ -n "$cpid" ] && wait "$cpid"
  missing=0
  while read -r size path; do
    case "$path" in *.bag) [ -s "$P/$(basename "$path" .bag).mcap" ] || missing=$((missing + 1)) ;; esac
  done < "$LIST"
  say "pass $pass done: $missing bags missing"
  [ "$missing" = 0 ] && { say ALL_DONE; exit 0; }
  sleep 1800
done
say "GAVE UP: $missing bags missing"; exit 2
