#!/usr/bin/env bash
# Print the Pi's Wi-Fi state and clock health. Run it on the Pi before and after a probe run and
# paste the output next to the results: Wi-Fi power save and a weak signal explain most latency tails.
# Needs the `iw` package (sudo apt install iw). Output may contain the SSID and MAC addresses:
# do not commit it.
set -u

iface="$(iw dev 2>/dev/null | awk '/Interface/ {print $2; exit}')"
if [[ -z "$iface" ]]; then
  echo "no Wi-Fi interface found (is iw installed?)" >&2
  exit 1
fi

date -u +"%Y-%m-%dT%H:%M:%SZ  interface $iface"
iw dev "$iface" link | grep -E 'freq|signal|tx bitrate|rx bitrate' || echo "not associated"
iw dev "$iface" get power_save
echo -n "cpu temp: "; awk '{printf "%.1f C\n", $1/1000}' /sys/class/thermal/thermal_zone0/temp
echo -n "load: "; cut -d' ' -f1-3 /proc/loadavg
chronyc tracking 2>/dev/null | grep -E 'System time|Last offset|RMS offset' || echo "chrony not running"
systemctl is-active robot-zenohd 2>/dev/null | sed 's/^/robot-zenohd: /'
