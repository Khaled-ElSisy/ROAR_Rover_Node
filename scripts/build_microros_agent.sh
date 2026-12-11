#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# build_microros_agent.sh
# Builds the micro-ROS Agent (the PC-side bridge between the STM32 and ROS 2).
#
# Usage:   bash scripts/build_microros_agent.sh [workspace_dir]
#          default workspace_dir = ~/microros_ws
# Needs:   ROS 2 Humble installed (scripts/setup_ros2_humble.sh)
# Result:  ~/microros_ws/install/  containing the micro_ros_agent package
# -----------------------------------------------------------------------------
set -eo pipefail   # (no -u: ROS setup files use unset variables)

WS="${1:-$HOME/microros_ws}"
ROS_DISTRO=humble

# shellcheck disable=SC1091
source /opt/ros/$ROS_DISTRO/setup.bash

echo ">>> [1/5] Create workspace at $WS"
mkdir -p "$WS/src"
cd "$WS"

echo ">>> [2/5] Clone micro_ros_setup ($ROS_DISTRO branch)"
if [[ ! -d src/micro_ros_setup ]]; then
    git clone -b $ROS_DISTRO https://github.com/micro-ROS/micro_ros_setup.git src/micro_ros_setup
fi

echo ">>> [3/5] Install dependencies and build micro_ros_setup"
sudo apt update
rosdep update
rosdep install --from-paths src --ignore-src -y
colcon build
# shellcheck disable=SC1091
source install/local_setup.bash

echo ">>> [4/5] Create and build the agent workspace"
ros2 run micro_ros_setup create_agent_ws.sh
ros2 run micro_ros_setup build_agent.sh
# shellcheck disable=SC1091
source install/local_setup.bash

echo ">>> [5/5] Serial port permission (dialout group)"
sudo usermod -aG dialout "$USER"

if ! grep -q "source $WS/install/local_setup.bash" ~/.bashrc; then
    echo "source $WS/install/local_setup.bash" >> ~/.bashrc
fi

echo
echo "Done. Open a NEW terminal, then run the agent with:"
echo "    bash scripts/run_agent.sh /dev/ttyUSB0"
