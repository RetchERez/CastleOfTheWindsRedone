#!/usr/bin/env bash
set -euo pipefail
bank=$(realpath "${1:?Specify the path to REDONE.AUD}")
destination=""
if [[ $# -ge 2 ]]; then destination=$(realpath -m "$2"); fi
cd "$(dirname "$0")"
: "${WATCOM:?Set WATCOM to the absolute Open Watcom installation path}"
export WATCOM
export INCLUDE="$WATCOM/h:$WATCOM/h/win"
export PATH="$WATCOM/binl64:$PATH"
source="$PWD/native_audio.c"
stage="${destination:-$PWD/win16-built}"
mkdir -p "$stage/AUDIOMOD"
python3 make_asset_bank.py "$stage"
cp AUDIO.INI "$stage/AUDIOMOD/"
cp "$bank" "$stage/AUDIOMOD/REDONE.AUD"
touch "$stage/AUDIOMOD/WAVONLY.ON"
cd "$stage"
for chapter in 1 2; do
    wcl -q -bt=windows -l=windows_dll -ms -s -bd -zu -wx -w4 \
        -dCHAPTER="$chapter" -i="$stage" -fe="COTAUD$chapter.DLL" "$source" mmsystem.lib
done
