#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# setup_ros2_humble.sh
# Installs ROS 2 Humble (desktop) + rosdep + colcon on Ubuntu 22.04 (native or WSL).
#
# Usage:   bash scripts/setup_ros2_humble.sh
# Notes:   - Ubuntu 22.04 (Jammy) is REQUIRED. Humble has no apt packages for 24.04.
#          - Safe to re-run: every step is idempotent.
# -----------------------------------------------------------------------------
set -euo pipefail

if [[ "$(. /etc/os-release && echo "$VERSION_CODENAME")" != "jammy" ]]; then
    echo "ERROR: ROS 2 Humble needs Ubuntu 22.04 (jammy). You are on: $(. /etc/os-release && echo "$PRETTY_NAME")"
    exit 1
fi

echo ">>> [1/6] Locale (UTF-8)"
sudo apt update
sudo apt install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

echo ">>> [2/6] Enable the 'universe' repository and base tools"
sudo apt install -y software-properties-common curl gnupg lsb-release
sudo add-apt-repository -y universe

echo ">>> [3/6] Add the ROS 2 apt repository"
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
    -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo "$UBUNTU_CODENAME") main" \
    | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

echo ">>> [4/6] Install ROS 2 Humble desktop + build tools"
sudo apt update
sudo apt upgrade -y
sudo apt install -y ros-humble-desktop \
                    python3-rosdep \
                    python3-colcon-common-extensions \
                    python3-pip \
                    python3-tk \
                    git dos2unix nano

echo ">>> [5/6] Initialise rosdep"
if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
    sudo rosdep init
fi
rosdep update

echo ">>> [6/6] Source ROS 2 automatically in every new terminal"
if ! grep -q "source /opt/ros/humble/setup.bash" ~/.bashrc; then
    echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
fi

echo
echo "Done. Open a NEW terminal (or run: source ~/.bashrc) and check with:"
echo "    ros2 --help"
echo "    ros2 run demo_nodes_cpp talker"
