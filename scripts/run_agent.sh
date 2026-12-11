#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# run_agent.sh
# Starts the micro-ROS Agent on the serial port wired to the STM32 (USART2, PA2/PA3).
#
# Usage:   bash scripts/run_agent.sh [device] [baud]
#          bash scripts/run_agent.sh                 -> /dev/ttyUSB0 @ 115200
#          bash scripts/run_agent.sh /dev/ttyACM0
# After it prints "running...", press the STM32 RESET button if the
# session is not established within a few seconds.
# -----------------------------------------------------------------------------
set -eo pipefail

DEV="${1:-/dev/ttyUSB0}"
BAUD="${2:-115200}"           # must match huart2.Init.BaudRate in Core/Src/usart.c
WS="${MICROROS_WS:-$HOME/microros_ws}"

# shellcheck disable=SC1091
source /opt/ros/humble/setup.bash
# shellcheck disable=SC1091
source "$WS/install/local_setup.bash"

if [[ ! -e "$DEV" ]]; then
    echo "ERROR: $DEV not found. Available serial devices:"
    ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null || echo "  (none - on WSL run scripts/usbipd_attach.ps1 first)"
    exit 1
fi

echo "Starting micro-ROS agent on $DEV @ $BAUD baud (Ctrl+C to stop)"
exec ros2 run micro_ros_agent micro_ros_agent serial -b "$BAUD" --dev "$DEV" "${@:3}"
