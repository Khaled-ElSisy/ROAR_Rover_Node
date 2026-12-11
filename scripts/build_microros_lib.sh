#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# build_microros_lib.sh
# Regenerates the micro-ROS static library (libmicroros.a + headers) for the
# rover node using the official Docker builder. Compiler flags are read
# automatically from firmware/rover_node/Makefile (target "print_cflags").
#
# When do I need this?
#   - after changing colcon.meta (e.g. more publishers/subscriptions)
#   - after adding custom message packages (extra_packages/)
#   - after changing CPU/FPU flags in the Makefile
#   - if microros_static_library/libmicroros/ is missing
# The builder always deletes and regenerates libmicroros/; this script backs
# up the old one first (delete the *_backup_* folder once the new one works).
#
# Usage (from the repo root, inside WSL/Linux):
#          bash scripts/build_microros_lib.sh
# -----------------------------------------------------------------------------
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT="$REPO_ROOT/firmware/rover_node"
IMAGE="microros/micro_ros_static_library_builder:humble"

cd "$PROJECT"

# The builder parses the Makefile; Windows line endings break it.
if command -v dos2unix > /dev/null; then
    dos2unix -q Makefile
fi

LIB_DIR=micro_ros_stm32cubemx_utils/microros_static_library/libmicroros
if [[ -d "$LIB_DIR" ]]; then
    # The builder deletes and replaces libmicroros/ - keep a backup in case the build fails.
    BACKUP="${LIB_DIR}_backup_$(date +%Y%m%d_%H%M%S)"
    echo ">>> Backing up the current library to $BACKUP"
    cp -r "$LIB_DIR" "$BACKUP"
fi

echo ">>> Pulling $IMAGE"
docker pull "$IMAGE"

echo ">>> Building (takes 5-15 minutes; needs internet)"
echo "    - When it prints 'Found CFLAGS' and asks 'Do you want to continue with them?', press y."
echo "    - The warning \"'rcutils' exports library 'dl' which couldn't be found\" is harmless."
docker run -it --rm \
    -v "$PROJECT":/project \
    --env MICROROS_LIBRARY_FOLDER=micro_ros_stm32cubemx_utils/microros_static_library \
    "$IMAGE"

echo
echo "Done. Result: firmware/rover_node/micro_ros_stm32cubemx_utils/microros_static_library/libmicroros/"
echo "Now rebuild the firmware (CubeIDE: Project > Clean, then Build)."
