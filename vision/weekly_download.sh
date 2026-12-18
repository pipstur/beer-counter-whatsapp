#!/usr/bin/env bash
# Weekly photo download. The downloader needs the chrome-profile that the
# listener keeps open, so stop the listener first and bring it back afterwards.
#
#   vision/weekly_download.sh [download_images.py args...]

APP_DIR="/home/darwin/beer-counter-whatsapp"
PYTHON="$APP_DIR/venv/bin/python"
PROFILE="$APP_DIR/chrome-profile"
PID_FILE="$APP_DIR/beer_counter.pid"

cd "$APP_DIR" || exit 1

listener_pids() {
    for pid in $(pgrep -f '(^|/)python[0-9.]*( -[a-zA-Z]+)* main\.py'); do
        [ "$(readlink "/proc/$pid/cwd")" = "$APP_DIR" ] && echo "$pid"
    done
}

wait_gone() {  # wait_gone <seconds> <pgrep -f pattern>
    for _ in $(seq "$1"); do
        pgrep -f "$2" > /dev/null || return 0
        sleep 1
    done
    return 1
}

restart_listener() {
    echo "$(date '+%F %T') restarting listener: $LISTENER_ARGS"
    # shellcheck disable=SC2086
    nohup "$PYTHON" -u main.py $LISTENER_ARGS > beer_counter.log 2>&1 &
    echo $! > "$PID_FILE"
}

LISTENER_PID=$(listener_pids | head -n1)
if [ -n "$LISTENER_PID" ]; then
    # keep whatever flags it was started with (e.g. --live)
    LISTENER_ARGS=$(tr '\0' ' ' < "/proc/$LISTENER_PID/cmdline" | sed -E 's/^.*main\.py ?//')
    echo "$(date '+%F %T') stopping listener (pid $LISTENER_PID)"
    kill -INT "$LISTENER_PID"  # KeyboardInterrupt, so main() closes the browser
    wait_gone 30 "user-data-dir=$PROFILE" || pkill -f "user-data-dir=$PROFILE"
    kill -0 "$LISTENER_PID" 2> /dev/null && kill "$LISTENER_PID"
    wait_gone 10 "user-data-dir=$PROFILE" || pkill -9 -f "user-data-dir=$PROFILE"
    trap restart_listener EXIT
else
    echo "$(date '+%F %T') listener not running, leaving it off"
fi

"$PYTHON" -u vision/download_images.py "$@"
