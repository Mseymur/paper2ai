#!/bin/sh
# Installs paper2ai for people who do not use a terminal otherwise, on a Mac or on Linux:
#   curl -fsSL https://raw.githubusercontent.com/Mseymur/paper2ai/main/install.sh | sh
# Everything goes into ~/.paper2ai/program, with a Python of its own; nothing on the computer is changed. The icon then
# starts paper2ai. Run the same line again to update. To remove it, delete that folder and the icon.
set -eu

main() {
    program="${PAPER2AI_HOME:-$HOME/.paper2ai}/program"
    source="${PAPER2AI_SOURCE:-https://github.com/Mseymur/paper2ai/archive/refs/heads/main.zip}"
    mkdir -p "$program"
    echo "Installing paper2ai. This takes a minute or two."
    if [ ! -x "$program/uv" ]; then          # uv, by Astral, fetches Python and the packages
        curl -fsSL https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$program" sh >/dev/null 2>&1
    fi
    [ -x "$program/uv" ] || { echo "The installer uv could not be fetched. Are you online?" >&2; exit 1; }
    export UV_PYTHON_INSTALL_DIR="$program/python" UV_PYTHON_PREFERENCE=only-managed
    [ -x "$program/env/bin/python" ] || "$program/uv" venv --quiet --python 3.12 "$program/env"
    "$program/uv" pip install --quiet --python "$program/env/bin/python" --upgrade --reinstall-package paper2ai "paper2ai @ $source"
    echo "paper2ai is installed. Its page opens now."
    PAPER2AI_BY_ICON=1 nohup "$program/env/bin/paper2ai" app >/dev/null 2>&1 &
    sleep 4                                  # the page first, so that the icon and how to use it are the last thing seen
    echo
    echo "HOW TO OPEN IT NEXT TIME"
    "$program/env/bin/paper2ai" icon
    echo "You can close this window."
}

main          # at the end, so that a download that breaks off runs nothing
