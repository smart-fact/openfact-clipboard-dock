#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
home="${PAPER_HOME:-$HOME/Library/Application Support/SmartFACT-Paper}"
export PLATFORMIO_CORE_DIR="${PAPER_CORE:-$home/core}"
envdir="${PAPER_ENV:-$home/venv}"
pio="$envdir/bin/pio"
if [[ ! -x "$pio" ]]; then
  mkdir -p "$home"
  python3 -m venv "$envdir"
  "$envdir/bin/python" -m pip install 'platformio==6.2.0'
fi
case "${1:-ports}" in
  build) exec "$pio" run ;;
  ports) exec "$pio" device list ;;
  install|monitor) ;;
  *) echo "Use ports, build, install or monitor"; exit 1 ;;
esac
port="${2:-}"
if [[ -z "$port" ]]; then
  shopt -s nullglob
  ports=(/dev/cu.usb* /dev/cu.wchusb* /dev/cu.SLAB*)
  if [[ ${#ports[@]} -ne 1 ]]; then
    echo "Connect just the M5Paper, or specify its /dev/cu… port after $1."
    "$pio" device list
    exit 1
  fi
  port="${ports[0]}"
fi
[[ "$port" == /dev/cu.* && -c "$port" ]] || { echo "Invalid Mac serial port"; exit 1; }
if [[ "$1" == monitor ]]; then exec "$pio" device monitor -p "$port" -b 115200; fi
"$pio" run
echo "Selected $port. Verify it belongs to the original M5Paper V1.1."
read -r -p "Type PAPER to back up and replace its current firmware: " answer
[[ "$answer" == PAPER ]] || exit 1
tool=("$envdir/bin/python" "$PLATFORMIO_CORE_DIR/packages/tool-esptoolpy/esptool.py" --chip esp32 --port "$port" --baud 460800)
info=$("${tool[@]}" flash_id)
echo "$info"
grep -q 'Detected flash size: 16MB' <<<"$info" || { echo "Expected 16 MB. Stopping."; exit 1; }
mkdir -p "$home/backups"
backup=$(mktemp -d "$home/backups/paper.XXXXXXXX")
echo "Private backup in $backup"
"${tool[@]}" read_flash 0 0x1000000 "$backup/original.bin"
[[ $(wc -c < "$backup/original.bin") -eq 16777216 ]] || exit 1
(cd "$backup" && shasum -a 256 original.bin > original.sha256)
"$pio" run -t upload --upload-port "$port"
