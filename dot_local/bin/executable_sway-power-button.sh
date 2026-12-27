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

if is_ac_online; then
    echo "sway-power-button: AC -> lock + screen off"
    if pgrep -x swayidle >/dev/null 2>&1; then
        # SIGUSR1 makes swayidle immediately enter idle: runs the AC profile's
        # dpms-off and swaylock commands, and arms the resume command for dpms on.
        pkill -USR1 -x swayidle
    else
        swaylock -f
        swaymsg output '*' dpms off >/dev/null 2>&1 || true
    fi
else
    echo "sway-power-button: battery -> suspend"
    systemctl suspend
fi
