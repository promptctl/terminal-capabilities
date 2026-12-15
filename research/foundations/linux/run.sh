#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
STUDY=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROBE=$STUDY/probe.py
if [ "${C8_LINUX_RUNNER_INNER:-0}" != 1 ]; then
    OUT=${1:?usage: bash research/foundations/linux/run.sh SCRATCH_DIRECTORY}
    OUT=$(mkdir -p -- "$OUT" && CDPATH= cd -- "$OUT" && pwd)
    if [ -n "$(find "$OUT" -mindepth 1 -maxdepth 1 -print -quit)" ]; then
        printf 'scratch directory must be empty: %s\n' "$OUT" >&2
        exit 2
    fi
    for command in xvfb-run dbus-run-session timeout xdotool import python3 dpkg-query; do
        command -v "$command" >/dev/null 2>&1 || {
            printf 'missing required command: %s\n' "$command" >&2
            exit 2
        }
    done
    exec xvfb-run -a -s '-screen 0 1280x800x24 -nolisten tcp' \
        dbus-run-session -- env C8_LINUX_RUNNER_INNER=1 \
        C8_LINUX_RUNNER_OUT="$OUT" C8_LINUX_RUNNER_ROOT="$ROOT" \
        sh "$0"
fi

OUT=$C8_LINUX_RUNNER_OUT
ROOT=$C8_LINUX_RUNNER_ROOT
WORK=$OUT/.work
PROBE=$ROOT/research/foundations/linux/probe.py
READY=$WORK/input-ready
PYTHON=$(command -v python3)
mkdir -p "$WORK" "$OUT/surfaces" "$OUT/profiles"

shell_quote() {
    # POSIX single-quote encoding for command arguments passed through app CLIs.
    printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"
}

probe_command() {
    case_name=$1
    record=$2
    layer=$3
    ready=$4
    command="$(shell_quote "$PYTHON") -I $(shell_quote "$PROBE") --output $(shell_quote "$record") --case $(shell_quote "$case_name") --input-wait-ms 12000 --ready-file $(shell_quote "$ready")"
    if [ "$layer" = tmux ]; then
        socket="c8-${case_name}"
        command="env TMUX_TMPDIR=$(shell_quote "$C8_TMUX_TMPDIR") tmux -L $(shell_quote "$socket") -f /dev/null new-session -x 80 -y 24 $(shell_quote "$command")"
    fi
    printf '%s' "$command"
}

launch_terminal() {
    app=$1
    title=$2
    child=$3
    case_home=$4
    case $app in
        gnome-terminal)
            timeout --signal=TERM --kill-after=2s 35s dbus-run-session -- env HOME="$case_home" XDG_CONFIG_HOME="$case_home/.config" XDG_CACHE_HOME="$case_home/.cache" gnome-terminal --wait --window --title="$title" --geometry=80x24 -- sh -c "exec $child" &
            ;;
        ptyxis)
            timeout --signal=TERM --kill-after=2s 35s dbus-run-session -- env HOME="$case_home" XDG_CONFIG_HOME="$case_home/.config" XDG_CACHE_HOME="$case_home/.cache" ptyxis --standalone --new-window --title="$title" --execute "$child" &
            ;;
        konsole)
            timeout --signal=TERM --kill-after=2s 35s dbus-run-session -- env HOME="$case_home" XDG_CONFIG_HOME="$case_home/.config" XDG_CACHE_HOME="$case_home/.cache" konsole --separate --nofork --title "$title" -e sh -c "exec $child" &
            ;;
        kitty)
            timeout --signal=TERM --kill-after=2s 35s dbus-run-session -- env HOME="$case_home" XDG_CONFIG_HOME="$case_home/.config" XDG_CACHE_HOME="$case_home/.cache" kitty --class "C8-$title" --title "$title" --override initial_window_width=80 --override initial_window_height=24 -- sh -c "exec $child" &
            ;;
        alacritty)
            timeout --signal=TERM --kill-after=2s 35s dbus-run-session -- env HOME="$case_home" XDG_CONFIG_HOME="$case_home/.config" XDG_CACHE_HOME="$case_home/.cache" alacritty --class "C8-$title,C8-$title" --option window.dimensions.columns=80 --option window.dimensions.lines=24 -e sh -c "exec $child" &
            ;;
        *)
            printf 'unsupported terminal case: %s\n' "$app" >&2
            return 2
            ;;
    esac
    LAUNCH_PID=$!
}

record_available() {
    app=$1
    if command -v "$app" >/dev/null 2>&1; then return 0; fi
    return 1
}

run_case() {
    app=$1
    layer=$2
    case_name=$3
    record=$WORK/$case_name.json
    screenshot=$OUT/surfaces/$case_name.png
    ready=$WORK/$case_name.ready
    title="C8_READY_$case_name"
    case_home=$OUT/profiles/$case_name
    mkdir -p "$case_home"
    python3 -I "$STUDY/profile_state.py" --home "$case_home" \
        --output "$WORK/$case_name.profile-start.json"
    tmux_tmp=
    if [ "$layer" = tmux ]; then
        tmux_tmp=$(mktemp -d /tmp/c8.XXXXXX)
        C8_TMUX_TMPDIR=$tmux_tmp
        export C8_TMUX_TMPDIR
    fi
    child=$(probe_command "$case_name" "$record" "$layer" "$ready")
    rm -f "$ready" "$record" "$screenshot"
    launch_terminal "$app" "$title" "$child" "$case_home"
    pid=$LAUNCH_PID
    window=
    tick=0
    while [ "$tick" -lt 150 ]; do
        if [ -f "$ready" ]; then
            window=$(xdotool search --onlyvisible --name "$title" 2>/dev/null | head -n 1 || true)
            if [ -n "$window" ]; then break; fi
        fi
        if ! kill -0 "$pid" 2>/dev/null; then break; fi
        sleep 0.1
        tick=$((tick + 1))
    done
    if [ -n "$window" ] && [ -f "$ready" ]; then
        python3 -I "$STUDY/host_actions.py" --window "$window" --title "$title" \
            --screenshot "$screenshot" --output "$WORK/$case_name.host.json" || true
    fi
    set +e
    wait "$pid"
    exit_status=$?
    set -e
    if [ -f "$ready" ]; then rm -f "$ready"; fi
    printf '%s\n' "$exit_status" > "$WORK/$case_name.launch-exit"
    python3 -I "$STUDY/profile_state.py" --home "$case_home" \
        --output "$WORK/$case_name.profile-end.json"
    rm -rf -- "$case_home"
    if [ "$layer" = tmux ] && command -v tmux >/dev/null 2>&1; then
        socket="c8-${case_name}"
        if TMUX_TMPDIR="$tmux_tmp" tmux -L "$socket" has-session >/dev/null 2>&1; then
            TMUX_TMPDIR="$tmux_tmp" tmux -L "$socket" kill-server >/dev/null 2>&1 || true
            printf '%s\n' 'server-remained-after-launch-exit' > "$WORK/$case_name.tmux-cleanup"
        else
            printf '%s\n' 'server-exited' > "$WORK/$case_name.tmux-cleanup"
        fi
        rm -rf -- "$tmux_tmp"
    fi
    if [ ! -s "$record" ]; then
        printf 'no child record for %s (launch exit %s)\n' "$case_name" "$exit_status" >&2
    fi
}

package_names='gnome-terminal ptyxis konsole kitty alacritty tmux xvfb dbus-x11 gir1.2-vte-2.91 python3-gi'
dpkg-query -W -f='${binary:Package}\t${Version}\n' $package_names 2>/dev/null > "$OUT/packages.tsv" || true

for app in gnome-terminal ptyxis konsole kitty alacritty; do
    if record_available "$app"; then
        for layer in direct tmux; do
            case_name="${app}-${layer}"
            run_case "$app" "$layer" "${case_name}"
        done
    else
        printf '%s\tnot-installed\n' "$app" >> "$WORK/not-attempted.tsv"
    fi
done

python3 -I "$STUDY/vte_policy.py" --output "$WORK/vte-policy.json" \
    --surfaces "$OUT/surfaces" || printf '%s\n' 'failed' > "$WORK/vte-policy.failed"
python3 -I "$STUDY/assemble.py" --output "$OUT/E23.json" --work "$WORK" --surfaces "$OUT/surfaces" --packages "$OUT/packages.tsv"
python3 -I "$STUDY/read.py" "$OUT/E23.json"
