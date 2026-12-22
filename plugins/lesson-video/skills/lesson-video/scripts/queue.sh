#!/bin/bash
# Batch-render audio + video for several modules from per-module content files, one after another.
# Usage: COURSE=CS101 SPOKEN="C S one zero one" OUTDIR=/path/out CONTENT=/path/content_dir [SUMMARY=/path/summary.pdf] \
#        [FIXES=/path/fixes.json] [NOANALOGY=1] [SIG="Prepared by ..."] bash queue.sh 1 2 3 ...
# Needs in CONTENT: content_m<N>.py (lesson-pack data). If one is missing and SUMMARY is set, it is parsed from the
# summary PDF with parse_pack.py first (check the printed counts in out/m<N>/parse.log against the PDF).
# fixes.json: FIXES, or WORK/fixes.json when it exists; without one the run goes on with the built-in fixes only.
# Takes about 27 min per module on 2 cores. Skips modules that have a `done` marker, so just start it again after a restart.
# Run it as a background job (run_in_background); never pass SIG unless the user asked for a signature.
WORK=${WORK:-/tmp/work}; SCRIPTS=${SCRIPTS:-$(cd "$(dirname "$0")" && pwd)}
: "${COURSE:?set COURSE}"; : "${SPOKEN:?set SPOKEN}"; : "${OUTDIR:?set OUTDIR}"; : "${CONTENT:?set CONTENT}"
mkdir -p "$WORK/out" && cd "$WORK" || exit 1
FIX=${FIXES:-$WORK/fixes.json}; FLAGS=(--course-spoken "$SPOKEN"); [ -f "$FIX" ] && FLAGS+=(--fix "$FIX") || echo "no fixes.json at $FIX: built-in fixes only" >> out/queue.log
AFLAGS=("${FLAGS[@]}"); [ -n "$SIG" ] && FLAGS+=(--signature "$SIG")   # the audio is never signed
VFLAGS=("${FLAGS[@]}")
[ -n "$NOCREDIT" ] && VFLAGS+=(--no-credit)
[ -n "$NOANALOGY" ] && { VFLAGS+=(--no-analogy); AFLAGS+=(--no-analogy); }
for m in "$@"; do
  D="$OUTDIR/Module $m"; mkdir -p "$D" out/m$m
  [ -f out/m$m/done ] && continue
  echo "$(date +%T) M$m audio start" >> out/queue.log
  if [ ! -f "$CONTENT/content_m$m.py" ] && [ -n "$SUMMARY" ]; then
    python3 -I "$SCRIPTS/parse_pack.py" "$SUMMARY" "$m" "$CONTENT/content_m$m.py" "$COURSE" > out/m$m/parse.log 2>&1
    echo "$(date +%T) M$m parsed: $(tail -n 2 out/m$m/parse.log | head -n 1 | cut -c1-150)" >> out/queue.log
  fi
  [ -f "$CONTENT/content_m$m.py" ] || { echo "$(date +%T) M$m skipped: no content_m$m.py" >> out/queue.log; continue; }
  python3 -I "$SCRIPTS/video_content.py" "$CONTENT/content_m$m.py" "$CONTENT/content_m${m}_video.py" 7 > out/m$m/vc.log 2>&1
  A=out/m$m/${COURSE}_Lesson${m}_Audio_Summary.mp3
  if [ ! -f "$A" ]; then
    python3 "$SCRIPTS/audio_summary.py" "$CONTENT/content_m$m.py" "$A" "${AFLAGS[@]}" > out/m$m/audio.log 2>&1 &
    python3 "$SCRIPTS/audio_summary.py" "$CONTENT/content_m$m.py" "$A" "${AFLAGS[@]}" --prewarm > out/m$m/audio_pre.log 2>&1 &
    wait
  fi
  cp "$A" "$D/" 2>>out/queue.log
  echo "$(date +%T) M$m audio done $(tail -n 1 out/m$m/audio.log | cut -c1-150)" >> out/queue.log
  V=out/m$m/${COURSE}_Module${m}_Video_Explainer.mp4
  if [ ! -f "$V" ]; then
    python3 "$SCRIPTS/lesson_video.py" "$CONTENT/content_m${m}_video.py" "$V" "${VFLAGS[@]}" > out/m$m/video.log 2>&1 &
    python3 "$SCRIPTS/lesson_video.py" "$CONTENT/content_m${m}_video.py" "$V" "${VFLAGS[@]}" --prewarm > out/m$m/video_pre.log 2>&1 &
    wait
  fi
  cp "$V" "$D/" 2>>out/queue.log
  echo "$(date +%T) M$m video done $(tail -n 1 out/m$m/video.log | cut -c1-150)" >> out/queue.log
  [ -f "$A" ] && [ -f "$V" ] && touch out/m$m/done
done
echo "$(date +%T) queue finished: $*" >> out/queue.log
