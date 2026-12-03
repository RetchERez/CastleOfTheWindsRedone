#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${WATCOM:?Set WATCOM to the absolute Open Watcom installation path}"
export WATCOM
export INCLUDE="$WATCOM/h:$WATCOM/h/win"
export PATH="$WATCOM/binl64:$PATH"
stage="$PWD/win16-built"
python3 make_asset_bank.py "$stage"
cp AUDIO.INI "$stage/AUDIOMOD/"
cd "$stage"
for chapter in 1 2; do
    wcl -q -bt=windows -l=windows_dll -ms -s -bd -zu -wx -w4 \
        -dCHAPTER="$chapter" -i="$stage" -fe="COTAUD$chapter.DLL" ../native_audio.c mmsystem.lib
done
