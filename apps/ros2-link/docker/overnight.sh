#!/usr/bin/env bash
# Run one or more long probe runs back to back, unattended, with AWDL held down on the Mac.
#
#   ROBOT_HOST=<pi-hostname-or-ip> ./overnight.sh
#
# The echo node must already be running on the Pi (inside tmux). Before each run the script records
# the Wi-Fi channel the Mac is on, so a channel change by the router during the night is visible.
# It asks for your password once (sudo), then keeps AWDL down in a loop, keeps the Mac awake with
# caffeinate, and on exit (also on Ctrl+C) stops both and brings AWDL back up.
#
# Environment:
#   HOURS      number of runs (default 2)
#   DURATION   seconds measured per run (default 3600)
#   LABEL      text for the run label (default "AWDL apagado")
#   ROBOT_HOST, ZENOH_PORT, IMAGE, RESULTS_DIR as in run.sh
set -uo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
results="${RESULTS_DIR:-$(dirname "$here")/results}"
hours="${HOURS:-2}"
duration="${DURATION:-3600}"
label="${LABEL:-AWDL apagado}"
: "${ROBOT_HOST:?set ROBOT_HOST to the hostname or IP address of the Pi}"

mkdir -p "$results"
log="$results/overnight-$(date +%Y%m%d-%H%M%S).log"

sudo -v || { echo "sudo is needed to hold AWDL down" >&2; exit 1; }

loop_pid=""
caf_pid=""
cleanup() {
  [[ -n "$loop_pid" ]] && kill "$loop_pid" 2>/dev/null
  [[ -n "$caf_pid" ]] && kill "$caf_pid" 2>/dev/null
  sudo -n ifconfig awdl0 up 2>/dev/null || sudo ifconfig awdl0 up
  echo "[$(date '+%F %T')] finished; AWDL brought back up" | tee -a "$log"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

caffeinate -dims &
caf_pid=$!
# The loop also keeps the sudo timestamp fresh, so the channel check below never prompts.
( while true; do sudo -n ifconfig awdl0 down 2>/dev/null; sleep 1; done ) &
loop_pid=$!

echo "[$(date '+%F %T')] $hours run(s) of $duration s, log $log" | tee -a "$log"
for i in $(seq 1 "$hours"); do
  channel="$(sudo -n wdutil info 2>/dev/null | grep -E 'Channel +:' | head -1 | sed -E 's/^ *Channel +: *//')"
  echo "[$(date '+%F %T')] run $i/$hours starts, Mac channel: ${channel:-unknown}" | tee -a "$log"
  ROBOT_HOST="$ROBOT_HOST" "$here/run.sh" probe ping --rate 20 --duration "$duration" \
    --label "E3-$i, $((duration / 60)) min, $label, canal ${channel:-?}" 2>&1 | tee -a "$log"
  echo "[$(date '+%F %T')] run $i/$hours ended (probe exit ${PIPESTATUS[0]})" | tee -a "$log"
done
