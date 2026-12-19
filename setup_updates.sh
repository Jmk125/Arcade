#!/usr/bin/env bash
# ============================================================================
#  Connects this arcade to its private GitHub repo, so the launcher's  SYSTEM > UPDATE GAMES  works.
#  setup.sh runs this for you. You can also run it by itself, any time:   bash ~/arcade/setup_updates.sh
#
#  One-time step: GitHub needs to know this Pi is allowed to read the repo. This script makes a
#  read-only "deploy key" and shows it to you - paste it into GitHub once (instructions are printed).
# ============================================================================
set -u
TARGET="${ARCADE_DIR:-$(cd "$(dirname "$0")" && pwd)}"
KEY="${ARCADE_KEY:-$HOME/.ssh/arcade_deploy}"
BRANCH=release
say()  { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!! %s\033[0m\n' "$*"; }
cd "$TARGET" || exit 1

URL="${ARCADE_REPO:-}"
if [ -z "$URL" ] && [ -f update_repo.txt ]; then
    URL="$(grep -v '^[[:space:]]*#' update_repo.txt | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' | grep -m1 .)"
fi
if [ -z "$URL" ]; then
    if [ -t 0 ]; then
        echo "Paste the repo address (like  git@github.com:yourname/arcade.git ) or press Enter to skip:"
        read -r URL
    fi
fi
if [ -z "$URL" ]; then
    warn "No repo address - skipping automatic updates. (Run  bash $TARGET/setup_updates.sh  later.)"
    exit 0
fi
echo "Update source: $URL"

command -v git >/dev/null 2>&1 || { warn "git is not installed (apt-get install git) - skipping updates."; exit 0; }

SSH="ssh -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ConnectTimeout=15"
case "$URL" in
    git@*|ssh://*)
        mkdir -p "$(dirname "$KEY")" && chmod 700 "$(dirname "$KEY")"
        if [ ! -f "$KEY" ]; then
            command -v ssh-keygen >/dev/null 2>&1 || { warn "ssh-keygen missing (apt-get install openssh-client)"; exit 0; }
            ssh-keygen -q -t ed25519 -N "" -C "arcade-pi-$(hostname)" -f "$KEY"
            echo "Made a new deploy key: $KEY"
        fi
        SSH="$SSH -i $KEY"
        ;;
esac
export GIT_SSH_COMMAND="$SSH" GIT_TERMINAL_PROMPT=0

# ---- can we read the repo? If not, show the key and wait while it gets added on GitHub
while ! git ls-remote --heads "$URL" >/dev/null 2>&1; do
    if [ -f "$KEY.pub" ]; then
        say "GitHub doesn't know this Pi yet - one-time step"
        cat <<MSG

  1. On your PC, open your arcade repo on github.com
  2. Settings  >  Deploy keys  >  Add deploy key
  3. Title: arcade pi      Key: paste the whole line below
     Leave "Allow write access" UNCHECKED  (the Pi only needs to read)

$(cat "$KEY.pub")

MSG
    else
        warn "Can't reach $URL"
    fi
    if [ ! -t 0 ] || [ -n "${ARCADE_NO_PROMPT:-}" ]; then
        warn "Skipping for now. Fix it, then run:  bash $TARGET/setup_updates.sh"
        exit 0
    fi
    printf "Press Enter once it's added to try again (or type s then Enter to skip for now): "
    read -r ans
    case "$ans" in s|S) warn "Skipped. Run  bash $TARGET/setup_updates.sh  when you're ready."; exit 0;; esac
done

if ! git ls-remote --heads "$URL" "$BRANCH" 2>/dev/null | grep -q .; then
    warn "The repo is reachable, but nothing has been released yet (no '$BRANCH' branch)."
    echo "On your PC run 'Publish Update.bat' and choose to release, then run  bash $TARGET/setup_updates.sh  again."
    exit 0
fi

# ---- turn this folder into a checkout of the release branch (saves and settings are untouched: they're git-ignored)
say "Connecting $TARGET to the release branch"
[ -d .git ] || git init -q -b "$BRANCH"
git config core.sshCommand "$SSH"
git config core.fileMode false
git config core.autocrlf false
git config user.name  "Arcade Pi"
git config user.email "arcade@localhost"
if git remote get-url origin >/dev/null 2>&1; then git remote set-url origin "$URL"; else git remote add origin "$URL"; fi
git fetch -q origin "+$BRANCH:refs/remotes/origin/$BRANCH" || { warn "fetch failed"; exit 0; }
git checkout -q -f -B "$BRANCH" "origin/$BRANCH"
touch .arcade-device
chmod +x ./*.sh 2>/dev/null
bash ./post_update.sh 2>&1 | sed 's/^/   /'
echo
echo "Updates are on. Open the arcade menu (Esc) > UPDATE GAMES to get the latest games."
echo "The arcade also checks quietly after it boots and tells you when something new is ready."
