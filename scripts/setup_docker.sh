#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# setup_docker.sh
# Installs Docker Engine inside Ubuntu 22.04 (native or WSL).
# Docker is only needed to (re)generate the micro-ROS static library.
#
# Usage:   bash scripts/setup_docker.sh
# Alternative on Windows: install "Docker Desktop" and enable
#          Settings > Resources > WSL integration for your Ubuntu distro.
# -----------------------------------------------------------------------------
set -euo pipefail

echo ">>> [1/4] Prerequisites"
sudo apt update
sudo apt install -y ca-certificates curl gnupg

echo ">>> [2/4] Docker apt repository"
sudo install -m 0755 -d /etc/apt/keyrings
if [[ ! -f /etc/apt/keyrings/docker.gpg ]]; then
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
fi
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

echo ">>> [3/4] Install Docker Engine"
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

echo ">>> [4/4] Let the current user run docker without sudo"
sudo usermod -aG docker "$USER"

# WSL does not always start services automatically
if ! sudo service docker status > /dev/null 2>&1; then
    sudo service docker start || true
fi

echo
echo "Done. Close and reopen the terminal (group change), then test with:"
echo "    docker run --rm hello-world"
echo "If the daemon is not running in WSL:  sudo service docker start"
