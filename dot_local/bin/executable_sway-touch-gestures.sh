#!/usr/bin/env bash
set -u

if [ -z "${SWAYSOCK:-}" ]; then
    SWAYSOCK=$(ls /run/user/"$(id -u)"/sway-ipc.*.sock 2>/dev/null | head -n1)
    [ -n "$SWAYSOCK" ] && export SWAYSOCK
fi

EV=""
for p in /sys/class/input/event*; do
    [ -r "$p/device/name" ] || continue
    if [ "$(cat "$p/device/name" 2>/dev/null)" = "ELAN9038:00 04F3:261A" ]; then
        EV="/dev/input/${p##*/}"
        break
    fi
done

if [ -z "$EV" ]; then
    echo "sway-touch-gestures: ELAN touchscreen event node not found" >&2
    exit 1
fi
if [ ! -r "$EV" ]; then
    echo "sway-touch-gestures: no read access to $EV (udev uaccess rule not applied?)" >&2
    exit 1
fi

exec /usr/bin/lisgd -d "$EV" \
    -t 200 -r 15 -m 800 \
    -g '3,LR,*,*,R,swaymsg workspace prev' \
    -g '3,RL,*,*,R,swaymsg workspace next' \
    -g '3,DU,*,*,R,/home/r1ppl3/.local/bin/fuzzel-window-switch.sh' \
    -g '3,UD,*,*,R,/home/r1ppl3/.local/bin/fuzzel-combi.sh'
