# 13 — Troubleshooting

Find your symptom, then work through the fixes in order.

## 1. Environment setup

| Symptom | Cause / fix |
|---|---|
| `Unable to locate package ros-humble-desktop` | You are on Ubuntu **24.04** (or 20.04). Humble needs **22.04**: `wsl --install -d Ubuntu-22.04`. Also check that `/etc/apt/sources.list.d/ros2.list` exists. |
| `Permission denied` during install | Prefix the command with `sudo`. |
| Copied command fails with odd errors | Browsers/PDFs insert non-breaking spaces or smart quotes. Retype the command, or use the scripts in `scripts/`. |
| `$'\r': command not found` when running a `.sh` | Windows line endings: `dos2unix scripts/*.sh` (or `sed -i 's/\r$//' file.sh`). |
| `rosdep: command not found` / `colcon: command not found` | `sudo apt install python3-rosdep python3-colcon-common-extensions`, then `sudo rosdep init && rosdep update`. |
| Agent build: `Package 'micro_ros_setup' not found` | You cloned into `src/src/`. Clone from the workspace root: `git clone -b humble https://github.com/micro-ROS/micro_ros_setup.git src/micro_ros_setup`. |
| `ros2: command not found` in a new terminal | `source /opt/ros/humble/setup.bash` (the setup script adds it to `~/.bashrc`). |
| `micro_ros_agent` package not found | `source ~/microros_ws/install/local_setup.bash`. |
| `git clone` fails with `Filename too long` | Clone with `-c core.longpaths=true` ([03 §6](03_Environment_Setup.md#6-clone-the-repository)). |
| CubeIDE refuses to open the `.ioc` / "newer version" | CubeIDE is older than the CubeMX that saved the `.ioc` (6.16.1). Update CubeIDE. |
| CubeIDE import shows no source files | You imported the repo root instead of `firmware/rover_node`, or chose the wrong toolchain. Re-import with **MCU ARM GCC**. |
| Docker: `Cannot connect to the Docker daemon` | WSL: `sudo service docker start`. Docker Desktop: start it and enable WSL integration. |
| Docker: `permission denied … docker.sock` | `sudo usermod -aG docker $USER`, then reopen the terminal (or prefix with `sudo`). |
| Library build stops at "Do you want to continue with them? (y/n)" | It is waiting for you: press **y**. |
| Library build: `'rcutils' exports library 'dl' which couldn't be found` | Harmless warning, ignore it. |

## 2. Build errors

| Symptom | Cause / fix |
|---|---|
| `fatal error: uxr/client/profile/transport/stream_framing/stream_framing_protocol.h: No such file or directory` (the file **does** exist) | **Windows path too long** for the compiler. Move/clone the repo to a short path such as `C:\roar\ROAR_Rover_Node` ([03 §6](03_Environment_Setup.md#6-clone-the-repository)). |
| `Makefile:…: *** missing separator. Stop.` | The `@echo $(CFLAGS)` line under `print_cflags:` starts with spaces. It must start with a **TAB**. |
| `rcl/rcl.h: No such file or directory` | `libmicroros/microros_include` is missing (fresh clone without the library, or a failed library build). Check the path in the Makefile, or regenerate ([07 §5](07_microROS_Integration.md#5-regenerating-the-micro-ros-library)). |
| `undefined reference to rclc_…` / `libmicroros.a: No such file` | Same as above: the library is missing, or CubeMX removed the `LDFLAGS +=` line. |
| `undefined reference to App_Main_Init` (or another `rover/` function) | CubeMX regeneration removed the `rover/` lines from the Makefile. Re-add them ([05 §8](05_How_the_Project_Was_Built.md#8-edit-the-makefile)). |
| `region RAM overflowed by N bytes` | Too much static RAM. Reduce `configTOTAL_HEAP_SIZE` a little or shrink static buffers. Check the **Build Analyzer**. |
| Errors about float ABI (`uses VFP register arguments`) | The library was built with different FPU flags. Regenerate it after any change to `CPU`/`FPU`/`FLOAT-ABI` in the Makefile. |
| Many `warning: ignoring return value of 'rcl_…'` | Normal for this code base; they do not stop the build. |

## 3. Flashing / debugging

| Symptom | Cause / fix |
|---|---|
| `No ST-Link detected` | USB cable/driver. Try another port; update the ST-Link firmware (*Help › ST-LINK Upgrade*). |
| `Target not found` / `Could not connect to target` | Board not powered, SWD wires swapped, or a missing GND. Connect NRST and try again. |
| Debug configuration missing or "project not found" | The project must be named **`rover_node`** (the launch file refers to it). Or create a new *STM32 C/C++ Application* configuration with `build/f412_microros.elf`. |
| Program stops in `HardFault_Handler` | Usually a stack overflow or a NULL pointer. Look at the call stack; increase the stack of the task you were in; check the FreeRTOS view for tasks with almost no stack left. |
| Stuck in `while(1)` right after an `xTaskCreate` | Not enough FreeRTOS heap to create the task. Lower stack sizes or raise `configTOTAL_HEAP_SIZE`. |
| Stuck in `Error_Handler()` | A CubeMX `MX_*_Init` failed, or the IMU mutex could not be created. Check the call stack. |

## 4. micro-ROS connection

| Symptom | Cause / fix |
|---|---|
| Status LED keeps **fast** blinking | No agent session. Work through the next rows. |
| Status LED does not blink at all | The firmware is not running (debugger paused, HardFault, or not flashed). |
| Agent: `Serial port not found … waiting for connection` | Wrong device, or adapter not passed into WSL. Run `scripts/usbipd_attach.ps1`, then `ls /dev/ttyUSB* /dev/ttyACM*`, or `dmesg -w` while replugging. |
| Agent: `Permission denied` on the port | Not in `dialout`: `sudo usermod -aG dialout $USER`, then `wsl --shutdown` and reopen. Quick test: `sudo chmod 666 /dev/ttyUSB0`. |
| Agent says `running…` but never `session established` | 1) Press STM32 **reset**. 2) TX/RX swapped: adapter RX must go to **PA2**, adapter TX to **PA3**. 3) Missing GND. 4) Baud ≠ 115200. |
| Two boards, one agent | Each board needs **its own agent** on its own serial device (e.g. rover on `/dev/ttyUSB0`, arm on `/dev/ttyUSB1`). |
| Session established, then `create_…` errors / topics missing | Entity limits exceeded (more publishers/subscriptions than `colcon.meta` allows) or the executor handle count (`MICROROS_EXECUTOR_HANDLES`) is too small ([07 §4](07_microROS_Integration.md#4-library-configuration-colconmeta)). |
| Topics visible but `ros2 topic echo` shows nothing | A different `ROS_DOMAIN_ID` between terminals or PCs. Make it the same everywhere. |
| Disconnects every few minutes | Electrical noise on the UART (motors!): shorten the wires, twist TX/RX with GND, and keep them away from motor and drill cables. The firmware reconnects by itself. |

## 5. Motors / sensors

| Symptom | Cause / fix |
|---|---|
| Wheels move for half a second, then stop | Expected: the command watchdog stops them after 500 ms. Publish wheel commands continuously (`ros2 topic pub -r 10 …`). |
| Wheel runs away to full speed | The motor and encoder signs disagree. Swap that encoder's A/B wires ([09 §6](09_Wheels_and_Velocity_Control.md#6-tuning-procedure)). |
| Wheel turns the wrong way | Swap the motor wires at its driver. |
| Measured wheel speed stays a bit below target | Expected with the P-only controller (Ki = 0). Add a small Ki ([09 §6](09_Wheels_and_Velocity_Control.md#6-tuning-procedure)). |
| Wheel speed oscillates | Kp too high: lower `VC_KP`. |
| Wheel position does not change while turning | Encoder not powered or not wired to the right timer pins ([04 §6](04_Hardware_and_Pinout.md#6-wiring-per-device)). |
| Drill keeps running after the test | Drill commands have no timeout: send `{data: [0, 0, <angle>]}`. |
| Drill command ignored | The message must contain **3** values: `[auger, drill, servo]`. |
| Servo buzzes at 0° or 180° | Pulse range too wide for this servo: narrow `SERVO_MIN_PULSE_US` / `SERVO_MAX_PULSE_US`. |
| Load-cell value is a large number, not kg | Not calibrated yet (`scale_factor` = 1.0). Follow [10 §5](10_Drill_Subsystem.md#5-hx711-load-cell). |
| Load-cell value stuck | HX711 not answering (DT never goes low → 200 ms timeout → 0). Check DT/SCK wiring and HX711 power. |
| IMU values all 0 | BNO055 not found on I2C: check SDA/SCL, power, and that the address is 0x28 (ADR low). |
| IMU heading jumps when motors run | Magnetic interference: move the IMU away from motors and power cables. |

## 6. Team test GUIs

| Symptom | Cause / fix |
|---|---|
| `ModuleNotFoundError: No module named 'rclpy'` | ROS 2 not sourced in this terminal: `source /opt/ros/humble/setup.bash`. Run with the system `python3`, not a conda/venv Python. |
| `No module named 'tkinter'` / `'PyQt5'` | `sudo apt install -y python3-tk python3-pyqt5`. |
| `couldn't connect to display` / no window opens | WSL without a display. On Windows 11, update WSL (`wsl --update`) so WSLg is available, then `wsl --shutdown` and reopen. Check that `echo $DISPLAY` is not empty. |
| GUI opens but the encoder/IMU labels never change | The agent is not running or the board is not connected: check `ros2 topic hz /wheel_encoder_Rev` in another terminal. |
| Wheels do not move from the PyQt GUI | In `rover_gui_node.py` a typed value is only sent after **Publish Velocities** is pressed. |
| Drill slider moves the "wrong" motor | GUI labels differ from firmware names: "Platform motor" = `data[0]` (firmware *auger*, PA1), "Auger motor" = `data[1]` (firmware *drill*, PA0). See [12 §12.1](12_Bringup_and_Testing.md#121-roar_rover_guipy-rover-and-drill-together-main-tool). |
| Drill commands jump between two values | Two GUIs publish `/drilling/motors_cmd` at the same time. Close one. |
