#!/usr/bin/env bash
set -u

OUT="${SWAY_ROTATE_OUTPUT:-eDP-1}"
if [ -z "${SWAYSOCK:-}" ]; then
    SWAYSOCK=$(ls /run/user/"$(id -u)"/sway-ipc.*.sock 2>/dev/null | head -n1)
    [ -n "$SWAYSOCK" ] && export SWAYSOCK
fi

apply() {
    case "$1" in
        normal)    t=normal ;;
        bottom-up) t=180 ;;
        left-up)   t=270 ;;
        right-up)  t=90 ;;
        *) return 0 ;;
    esac
    swaymsg output "$OUT" transform "$t" >/dev/null 2>&1
}

monitor-sensor --accel 2>/dev/null | while IFS= read -r line; do
    case "$line" in
        *"Accelerometer orientation changed:"*)
            apply "${line##*: }"
            ;;
        *"Has accelerometer (orientation:"*)
            ori=${line#*orientation: }
            ori=${ori%%,*}
            ori=${ori%)}
            apply "$ori"
            ;;
    esac
done
