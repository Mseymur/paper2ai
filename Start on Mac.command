#!/bin/sh
# Double-click this file: the first time it installs paper2ai, after that it opens it.
program="${PAPER2AI_HOME:-$HOME/.paper2ai}/program/env/bin/paper2ai"
beside="$(dirname "$0")/install.sh"
if [ -x "$program" ]; then
    PAPER2AI_BY_ICON=1 nohup "$program" app >/dev/null 2>&1 &
    sleep 2
    echo "paper2ai opens in your browser. You can close this window."
elif [ -f "$beside" ]; then
    sh "$beside"
else
    script=$(curl -fsSL https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.sh) && sh -c "$script"
fi || echo "That did not work. Are you online? If so, please tell us: https://github.com/Mseymur/paper2ai/issues"
