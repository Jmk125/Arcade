#!/usr/bin/env bash
# Runs on the Pi after every update (and after "undo last update"). Safe to run any number of times.
cd "$(dirname "$0")" || exit 0

# 1. Games retired in retired.txt: hide them. (The launcher ignores folders that start with an underscore.)
if [ -f retired.txt ]; then
    while IFS= read -r line; do
        g="$(printf '%s' "${line%%#*}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
        [ -z "$g" ] && continue
        if [ -d "games/$g" ] && [ ! -e "games/_$g" ]; then
            mv "games/$g" "games/_$g" && echo "hid retired game: $g"
        fi
    done < retired.txt
fi

# 2. Python packages the games need (a no-op when they are already there)
if [ -f requirements.txt ] && [ -x .venv/bin/pip ]; then
    .venv/bin/pip install -q -r requirements.txt || echo "(pip could not update packages - will retry next update)"
fi
exit 0
