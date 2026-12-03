#!/bin/shXS
set -eu
pid=$(systemctl show ad-agent.service --property=MainPID --value)
case "$pid" in
  ''|0|*[!0-9]*) echo "ad-agent is not running." >&2; exit 1 ;;
esac
env_file="/proc/$pid/environ"
if [ ! -r "$env_file" ]; then
  echo "Cannot read the active ad-agent environment." >&2
  exit 1
fi
token=$(tr '\000' '\n' < "$env_file" | sed -n 's/^ESP32_LOCAL_TOKEN=//p' | head -n1)
if [ -z "$token" ]; then
  echo "ESP32_LOCAL_TOKEN is not set for ad-agent." >&2
  exit 1
fi
printf '%s\n' "$token"
