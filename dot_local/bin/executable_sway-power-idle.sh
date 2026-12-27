#!/usr/bin/env bash
set -u

if [ -z "${SWAYSOCK:-}" ]; then
    SWAYSOCK=$(ls /run/user/"$(id -u)"/sway-ipc.*.sock 2>/dev/null | head -n1)
    [ -n "$SWAYSOCK" ] && export SWAYSOCK
fi

is_ac_online() {
    local d type online
    for d in /sys/class/power_supply/*; do
        [ -r "$d/type" ] || continue
        type=$(cat "$d/type" 2>/dev/null || true)
        [ "$type" = "Mains" ] || continue
        online=$(cat "$d/online" 2>/dev/null || true)
        [ "$online" = "1" ] && return 0
    done
    return 1
}

start_idle() {
    local mode="$1"
    pkill -x swayidle 2>/dev/null || true
    local i
    for i in 1 2 3 4 5 6 7 8 9 10; do
        pgrep -x swayidle >/dev/null 2>&1 || break
        sleep 0.1
    done
    if [ "$mode" = "ac" ]; then
        swayidle -w \
            timeout 900 'swaymsg output "*" dpms off' resume 'swaymsg output "*" dpms on' \
            timeout 930 'swaylock -f' \
            before-sleep 'swaylock -f' \
            after-resume 'swaymsg output "*" dpms on' \
            lock 'swaylock -f' \
            unlock 'swaymsg output "*" dpms on' &
    else
        swayidle -w \
            timeout 300 'swaymsg output "*" dpms off' resume 'swaymsg output "*" dpms on' \
            timeout 330 'swaylock -f' \
            timeout 900 'systemctl suspend' \
            before-sleep 'swaylock -f' \
            after-resume 'swaymsg output "*" dpms on' \
            lock 'swaylock -f' \
            unlock 'swaymsg output "*" dpms on' &
    fi
    echo "sway-power-idle: applied mode=$mode (swayidle pid $!)"
}

echo "sway-power-idle: starting (SWAYSOCK=${SWAYSOCK:-unset})"
mode=""
while :; do
    if is_ac_online; then new_mode="ac"; else new_mode="battery"; fi
    if [ "$new_mode" != "$mode" ] || ! pgrep -x swayidle >/dev/null 2>&1; then
        if [ "$new_mode" != "$mode" ]; then
            echo "sway-power-idle: mode ${mode:-none} -> $new_mode"
        else
            echo "sway-power-idle: swayidle missing; restarting ($new_mode)"
        fi
        mode="$new_mode"
        start_idle "$mode"
    fi
    sleep 2
done
