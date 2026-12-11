# Scripts

PC-side helper scripts. Run the `.sh` scripts from the repo root inside **WSL / Ubuntu 22.04**, and the `.ps1`
script in **Windows PowerShell as Administrator**.

| Script | What it does | Details |
|---|---|---|
| `setup_ros2_humble.sh` | Installs ROS 2 Humble, rosdep, colcon (Ubuntu 22.04 only) | [03 §2](../docs/03_Environment_Setup.md#2-ros-2-humble) |
| `build_microros_agent.sh [ws]` | Builds the micro-ROS Agent in `~/microros_ws` | [03 §3](../docs/03_Environment_Setup.md#3-micro-ros-agent) |
| `run_agent.sh [dev] [baud]` | Starts the agent on the serial port wired to USART2 | [03 §12](../docs/03_Environment_Setup.md#12-first-connection) |
| `usbipd_attach.ps1 [-BusId x-y]` | Shares the USB-TTL adapter from Windows into WSL | [03 §11](../docs/03_Environment_Setup.md#11-pass-the-usb-uart-adapter-into-wsl-windows-only) |
| `setup_docker.sh` | Installs Docker (only needed to rebuild the micro-ROS library) | [03 §4](../docs/03_Environment_Setup.md#4-docker-optional-only-to-regenerate-the-micro-ros-library) |
| `build_microros_lib.sh` | Regenerates `libmicroros.a` with the official Docker builder | [07 §5](../docs/07_microROS_Integration.md#5-regenerating-the-micro-ros-library) |

## Team test GUIs (`test_gui/`)

The desktop tools the team used last season to drive and check the rover. Each one is a small ROS 2 node
with a window. Run them on the PC (WSL/Ubuntu with ROS 2 Humble sourced) **while the agent is running**.

| Script | Window | Publishes | Subscribes | Needs |
|---|---|---|---|---|
| `test_gui/roar_rover_gui.py` | **Main tool.** Rover and drill in one window (Tkinter) | `/Wheel_RadPerSec` at 20 Hz, `/drilling/motors_cmd` at 5 Hz | `/wheel_encoder_Rev`, `/imu` | `python3-tk` |
| `test_gui/rover_gui_node.py` | Wheels only (PyQt5) | `/Wheel_RadPerSec` at 20 Hz | `/wheel_encoder_Rev`, `/imu` | `python3-pyqt5` |
| `test_gui/drill_publisher_gui.py` | Drill only (Tkinter) | `/drilling/motors_cmd` at 5 Hz | – | `python3-tk` |

```bash
sudo apt install -y python3-tk python3-pyqt5      # once
source /opt/ros/humble/setup.bash
python3 scripts/test_gui/roar_rover_gui.py
```

How to use each window, and what to check, is in
[12 Bring-up & Testing §12](../docs/12_Bringup_and_Testing.md#12-team-test-guis).
