#!/usr/bin/env bash
# Runs the pinned PrusaSlicer on 64-bit Linux, downloading it the first time
# (about a minute). It needs no display, so it works in a container and in CI.
#
# The program comes from Flathub, but it is started directly because
# "flatpak run" needs a desktop session.
set -euo pipefail

VERSION=2.9.7 # keep in step with generator/slice.py
# To find the commit of another version:
#   flatpak remote-info --log flathub com.prusa3d.PrusaSlicer
COMMIT=22caa5995fef8170cbed1d404f993996e5552e47159391666a7b096a85d8f641
RUNTIME=org.gnome.Platform//50

export FLATPAK_USER_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/bahtinov/prusa-slicer-$VERSION"
done_file="$FLATPAK_USER_DIR/.installed"

if [ ! -e "$done_file" ]; then
  {
    echo "Downloading PrusaSlicer $VERSION..."
    if ! command -v flatpak; then
      sudo=$([ "$(id -u)" = 0 ] || echo sudo)
      $sudo apt-get update -q
      $sudo apt-get install -q -y --no-install-recommends flatpak
    fi
    flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
    flatpak install --user --noninteractive --no-related flathub "$RUNTIME" com.prusa3d.PrusaSlicer
    flatpak update --user --noninteractive --no-related --commit="$COMMIT" com.prusa3d.PrusaSlicer
    touch "$done_file"
  } >&2
fi

app="$FLATPAK_USER_DIR/app/com.prusa3d.PrusaSlicer/current/active/files"
runtime="$FLATPAK_USER_DIR/runtime/${RUNTIME%//*}/x86_64/${RUNTIME#*//}/active/files/lib"
exec "$runtime/x86_64-linux-gnu/ld-linux-x86-64.so.2" \
  --library-path "$app/lib:$runtime/x86_64-linux-gnu:$runtime" "$app/bin/prusa-slicer" "$@"
