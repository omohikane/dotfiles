#!/usr/bin/env bash
set -u

if [ -z "${SWAYSOCK:-}" ]; then
    SWAYSOCK=$(ls /run/user/"$(id -u)"/sway-ipc.*.sock 2>/dev/null | head -n1)
    [ -n "$SWAYSOCK" ] && export SWAYSOCK
fi

if pgrep -x wvkbd-mobintl >/dev/null 2>&1; then
    # 34 = SIGRTMIN: toggle wvkbd visibility
    pkill -34 -x wvkbd-mobintl || true
else
    setsid wvkbd-mobintl -H 340 -L 280 >/dev/null 2>&1 &
fi
