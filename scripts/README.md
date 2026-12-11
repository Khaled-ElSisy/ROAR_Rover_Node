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

## Team test tools: to be added

> **TODO:** the test scripts the team uses on the rover (driving the wheels, sending drill commands,
> watching feedback) will be added here. Until then, every test in
> [12 Bring-up & Testing](../docs/12_Bringup_and_Testing.md) uses plain `ros2` command-line tools.
