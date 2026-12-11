# 03 — Environment Setup

Follow the steps **in order**. Each one ends with a ✅ **check**. Do not continue until the check passes.

Overview:

```mermaid
flowchart LR
    A[1 WSL + Ubuntu 22.04] --> B[2 ROS 2 Humble]
    B --> C[3 micro-ROS Agent]
    A --> D[4 Docker - optional]
    E[5 STM32CubeIDE / CubeMX] --> F[6 Clone repo]
    F --> G[7 micro-ROS library]
    G --> H[8 Import project]
    H --> I[9 Build]
    I --> J[10 Flash and debug]
    C --> K[11 USB into WSL]
    J --> L[12 First connection]
    K --> L
```

Expected time: about 2–4 hours, mostly downloads. You need about 25 GB of free disk space.

---

## 1. WSL 2 + Ubuntu 22.04 (Windows only)

Skip this step if you run native Ubuntu 22.04.

1. Open **PowerShell as Administrator** and run:
   ```powershell
   wsl --install -d Ubuntu-22.04
   ```
   (You can also install "Ubuntu 22.04.x LTS" from the Microsoft Store.)
2. Reboot when asked. Ubuntu then opens and asks for a **Linux username and password**. Remember the password; `sudo` needs it.
3. Update Ubuntu:
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

> ⚠️ Use **22.04**, not 24.04. ROS 2 Humble does not install on 24.04. If you already have 24.04, install
> 22.04 next to it (`wsl --install -d Ubuntu-22.04`) and use that one.

✅ **Check:** in Ubuntu, `lsb_release -a` prints `Ubuntu 22.04.x LTS`.

Useful facts:

- Your Windows `C:` drive is at `/mnt/c/` inside WSL.
- `wsl --list --verbose` (PowerShell) shows the installed distros. Make sure the 22.04 one is **VERSION 2**.
- `explorer.exe .` in WSL opens the current Linux folder in Windows Explorer.

## 2. ROS 2 Humble

From the repo's `scripts/` folder (or copy the script into WSL first):

```bash
bash scripts/setup_ros2_humble.sh
```

The script does the official ROS 2 Humble Debian install:

- sets the locale;
- adds the ROS apt key and repository;
- installs `ros-humble-desktop`, `python3-rosdep`, `python3-colcon-common-extensions`, `python3-tk`, `git`, `dos2unix` and `nano`;
- runs `rosdep init` and `rosdep update`;
- adds `source /opt/ros/humble/setup.bash` to `~/.bashrc`.

<details><summary>Manual commands (same as the script)</summary>

```bash
sudo apt update && sudo apt install -y locales software-properties-common curl
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
sudo add-apt-repository -y universe
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
sudo apt update && sudo apt upgrade -y
sudo apt install -y ros-humble-desktop python3-rosdep python3-colcon-common-extensions python3-tk git dos2unix nano
sudo rosdep init
rosdep update
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```
</details>

✅ **Check:** open a new terminal, run `ros2 run demo_nodes_cpp talker`, and in a second terminal run
`ros2 run demo_nodes_py listener`. The listener prints "I heard: Hello World…".

## 3. micro-ROS Agent

```bash
bash scripts/build_microros_agent.sh          # builds into ~/microros_ws
```

What it does:

1. Creates `~/microros_ws/src`.
2. Clones `micro_ros_setup` (branch `humble`) **directly into `src/micro_ros_setup`**.
3. Runs `rosdep install` and `colcon build`.
4. Runs `ros2 run micro_ros_setup create_agent_ws.sh` and `ros2 run micro_ros_setup build_agent.sh`.
5. Adds you to the `dialout` group, which serial ports require.
6. Adds `source ~/microros_ws/install/local_setup.bash` to `~/.bashrc`.

<details><summary>Manual commands</summary>

```bash
source /opt/ros/humble/setup.bash
mkdir -p ~/microros_ws/src && cd ~/microros_ws
git clone -b humble https://github.com/micro-ROS/micro_ros_setup.git src/micro_ros_setup
rosdep update && rosdep install --from-paths src --ignore-src -y
colcon build
source install/local_setup.bash
ros2 run micro_ros_setup create_agent_ws.sh
ros2 run micro_ros_setup build_agent.sh
source install/local_setup.bash
sudo usermod -aG dialout $USER
```
Run the `git clone` from the workspace root (`~/microros_ws`), **not** from inside `src/`. Otherwise you
end up with `src/src/micro_ros_setup` and the build finds nothing.
</details>

✅ **Check:** close and reopen the terminal, then run
`ros2 run micro_ros_agent micro_ros_agent --help`. It prints the agent's usage text.

## 4. Docker (optional: only to regenerate the micro-ROS library)

The repo already contains a prebuilt micro-ROS library, so **you can skip this** until you need to change
the library (see [07 §5](07_microROS_Integration.md#5-regenerating-the-micro-ros-library)).

Choose one of:

- **Docker Desktop for Windows**: install it, then enable *Settings › Resources › WSL integration* for Ubuntu-22.04.
- **Docker Engine inside WSL**: `bash scripts/setup_docker.sh`. Afterwards, reopen the terminal. If the daemon is not running, start it with `sudo service docker start`.

✅ **Check:** `docker run --rm hello-world` prints "Hello from Docker!".

## 5. STM32CubeIDE and STM32CubeMX (Windows)

1. Download **STM32CubeIDE** from st.com (free ST account needed) and install it with default options. Accept the ST-Link driver installation.
2. Download **STM32CubeMX** (optional but recommended; the `.ioc` was last saved with **6.16.1**).
3. CubeIDE must be **at least as new** as CubeMX. An older IDE refuses `.ioc` files from a newer CubeMX.
4. The first time you open the `.ioc`, CubeMX may ask to download the **STM32Cube FW_F4 V1.28.3** package. Accept.

✅ **Check:** CubeIDE starts. Plug in the ST-Link; Windows Device Manager shows "STMicroelectronics STLink"
with no warning icon.

## 6. Clone the repository

Clone to a **short path without spaces**, e.g. `C:\roar\ROAR_Rover_Node`. Use the repository URL shown
on the GitHub page (green **Code** button):

```bash
# in Git Bash / PowerShell
mkdir C:/roar
cd C:/roar
git clone -c core.longpaths=true <repo-url> ROAR_Rover_Node
```

> `-c core.longpaths=true` is **required on Windows**. Some micro-ROS header paths are longer than Windows'
> default 260-character limit; without it the clone fails with `Filename too long`. It is harmless on Linux.
>
> Keep the path **short** as well: even after a successful clone, the compiler cannot open very long header
> paths, and the build stops with `fatal error: uxr/client/profile/transport/stream_framing/stream_framing_protocol.h: No such file or directory`.

✅ **Check:** `firmware/rover_node/micro_ros_stm32cubemx_utils/microros_static_library/libmicroros/libmicroros.a`
exists (about 34 MB).

## 7. micro-ROS static library

- **Normal case:** the prebuilt library is in the repo. Nothing to do.
- **If `libmicroros/` is missing or you changed the micro-ROS configuration:** from WSL, in the repo root, run:
  ```bash
  bash scripts/build_microros_lib.sh
  ```
  Answer **y** when it shows the detected CFLAGS. It takes 5–15 minutes. Details are in [07 §5](07_microROS_Integration.md#5-regenerating-the-micro-ros-library).

## 8. Import the firmware into CubeIDE

1. Start CubeIDE and pick (or create) a workspace folder.
2. **File › Import… › C/C++ › Existing Code as Makefile Project** → Next.
3. **Existing Code Location:** browse to `…/ROAR_Rover_Node/firmware/rover_node`.
4. **Toolchain for Indexer Settings:** select **MCU ARM GCC**.
5. **Project Name:** `rover_node`.
6. Finish.

The project appears in the Project Explorer as **`rover_node`**. The launch configuration
(`f412_microros.launch`) refers to this name, so keep it.

✅ **Check:** the project tree shows `Core`, `Drivers`, `Middlewares`, `rover`, `micro_ros_stm32cubemx_utils`.

## 9. Build

- In CubeIDE, select the project and press **Build** (hammer icon), or use *Project › Build Project*.
- CubeIDE runs `make all` with its bundled `arm-none-eabi-gcc`.

<details><summary>Alternative: build from WSL / Linux</summary>

```bash
sudo apt install -y gcc-arm-none-eabi make
cd firmware/rover_node
make -j$(nproc)
```
</details>

✅ **Check:** the console ends with the `arm-none-eabi-size` table and no errors. These files exist:

- `firmware/rover_node/build/f412_microros.elf` (used for flashing/debugging)
- `firmware/rover_node/build/f412_microros.hex` and `.bin`
- `firmware/rover_node/build/f412_microros.map` (memory map)

To clean: *Project › Clean…* or `make clean`, which deletes `build/`.

## 10. Flash and debug

1. Connect the ST-Link to the board's SWD header: SWDIO, SWCLK, GND, 3V3 and **NRST**. Power the board.
2. **Run › Debug Configurations…** → *STM32 C/C++ Application* → **f412_microros** (imported from `f412_microros.launch`, project `rover_node`).
   If it is not listed: *File › Import › Run/Debug › Launch Configurations* → select `firmware/rover_node`. Or create a new *STM32 C/C++ Application* configuration with *C/C++ Application* = `build/f412_microros.elf`.
3. Press **Debug**. CubeIDE builds, flashes and stops at `main()`. Press **Resume (F8)** to run.
4. To flash without debugging, use **Run** instead of Debug, or flash and then terminate the debug session; the program keeps running.

Debugger settings stored in the launch file:

- ST-Link GDB server
- SWD

✅ **Check:** after Resume, the status LED on **PB2** blinks fast (toggles every 100 ms): the micro-ROS task is waiting for the agent. That is normal.

## 11. Pass the USB-UART adapter into WSL (Windows only)

1. Wire the adapter to the board (adapter RX → **PA2**, adapter TX → **PA3**, GND → GND) and plug it into the PC.
2. First time only, in **PowerShell as Administrator**: `winget install usbipd`. Then reopen PowerShell as admin.
3. Run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\usbipd_attach.ps1
   ```
   Pick the BUSID of the adapter (e.g. "USB-SERIAL CH340", "CP210x"). The script runs `usbipd bind` and `usbipd attach --wsl`.
4. Repeat step 3 whenever you unplug the adapter or restart Windows. WSL must be open when you attach.

✅ **Check (WSL):** `ls /dev/ttyUSB* /dev/ttyACM*` shows the device. If you are unsure which device it is, run
`dmesg -w` and replug the adapter.

## 12. First connection

1. In WSL:
   ```bash
   bash scripts/run_agent.sh /dev/ttyUSB0
   ```
2. Press the STM32 **RESET** button (or just wait; the firmware pings the agent about every 150 ms).
3. The agent log shows `running...`, then `create_client`, `session established`, and then several `participant/topic/publisher/subscriber created` lines.
4. The status LED (PB2) changes to a slow blink (toggles every 500 ms): the node is connected.
5. In a second WSL terminal:
   ```bash
   ros2 node list           # → /stm32_Rover_node
   ros2 topic list          # → /wheel_encoder_Rev, /imu, /drilling/sensor_feedback, /Wheel_RadPerSec, /drilling/motors_cmd, ...
   ros2 topic hz /wheel_encoder_Rev   # ≈ 10 Hz
   ```

✅ **Check:** `ros2 topic echo /imu` prints IMU messages. 🎉 Your environment is complete. Next:
[12 Bring-up & Testing](12_Bringup_and_Testing.md) before moving real motors.

If anything fails, see [13 Troubleshooting](13_Troubleshooting.md).
