# 02 — Tools

This chapter explains **what** each tool is and **why** we use it. Installation steps are in
[03 Environment Setup](03_Environment_Setup.md).

| Tool | Version used | Runs on | Used for |
|---|---|---|---|
| STM32CubeMX | 6.x | Windows | Pin/clock/peripheral configuration, code generation (`.ioc`) |
| STM32Cube FW_F4 package | 1.28.3 | (inside CubeMX) | HAL drivers, CMSIS, FreeRTOS sources |
| STM32CubeIDE | latest 1.x/2.x | Windows | Editing, building, flashing, debugging |
| GNU Arm toolchain (`arm-none-eabi-gcc`, `make`) | bundled with CubeIDE | Windows | Compiling the firmware |
| ST-Link (V2 / V3 / on-board) | – | USB | Flashing and debugging over SWD |
| Windows 10/11 + **WSL 2** | – | Windows | Running Linux tools on the same PC |
| **Ubuntu 22.04 LTS** | 22.04 (**not** 24.04) | WSL / native | ROS 2 Humble host |
| **ROS 2 Humble** | Humble Hawksbill | Ubuntu | ROS 2 tools, test commands |
| **micro-ROS Agent** | `micro_ros_setup` humble branch | Ubuntu | Bridge between the STM32 and ROS 2 |
| **micro_ros_stm32cubemx_utils** | `humble` branch (commit `bd531b2`) | in repo | micro-ROS static library + UART transport for STM32 |
| **Docker** | Docker Engine or Docker Desktop | Ubuntu / Windows | Regenerating the micro-ROS static library |
| **usbipd-win** | latest | Windows | Passing the USB-UART adapter into WSL |
| USB-to-TTL adapter (CP2102, CH340, FT232…) | 3.3 V logic | USB | The physical micro-ROS link to the STM32 |
| Git | any | both | Version control |

---

## 1. STM32CubeMX

ST's graphical configurator. You open `firmware/rover_node/f412_microros.ioc` and, by clicking, you choose:

- which pins are UART / PWM / encoder / ADC / I2C / GPIO,
- the clock tree (the CPU runs at 100 MHz from the internal HSI oscillator and the PLL),
- peripheral parameters (baud rates, timer prescalers and periods, DMA streams, interrupt priorities),
- middleware (FreeRTOS: heap size, the default task).

Pressing **GENERATE CODE** rewrites the files in `Core/` and the `Makefile`. Your own code survives only if it
is inside `/* USER CODE BEGIN … */ … /* USER CODE END … */` blocks. Our application code lives in `rover/`,
which CubeMX never touches. See [14 Contributing](14_Contributing.md#3-regenerating-code-with-cubemx).

Important project settings already stored in the `.ioc`:

- **Toolchain/IDE = Makefile.** The micro-ROS library generator reads the compiler flags from the Makefile, which is why this is a Makefile project instead of a CubeIDE "managed" project.
- **Firmware package = STM32Cube FW_F4 V1.28.3.**
- *Generate peripheral initialization as a pair of .c/.h files per peripheral*: enabled (so we get `usart.c`, `tim.c`, `adc.c`, `i2c.c`…).

## 2. STM32CubeIDE

An Eclipse-based IDE from ST. It bundles the GCC toolchain, `make`, the ST-Link GDB server and a debugger UI
(breakpoints, Live Expressions, SFR register view, FreeRTOS task view).

We import the firmware as an **"Existing Code as Makefile Project"**. CubeIDE then simply runs `make`, so the
`Makefile` is the single source of truth for which files get compiled.

The flash/debug configuration is stored in `firmware/rover_node/f412_microros.launch`:

- Project: **rover_node** (use this name when you import the project)
- Debug probe: **ST-Link GDB server**, interface **SWD**
- Program: `build/f412_microros.elf`

Useful CubeIDE features for this project:

- **Live Expressions**: watch globals in real time without stopping the CPU. Good ones to watch on this
  board: `g_left_velocity_cmd`, `g_right_velocity_cmd`, `left_controller`, `right_controller`,
  `microros_state`, `g_bno055_data`, `drill_position`, `drill_current_weight`, `servo_msg`.
- **Build Analyzer**: RAM/Flash usage per section.
- **FreeRTOS Task List** (Window → Show View → FreeRTOS): stack high-water marks per task.

## 3. GNU Arm toolchain and Make

`arm-none-eabi-gcc` cross-compiles C for the Cortex-M4F. Flags used (from the `Makefile`):
`-mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard -Og -g`.

The micro-ROS library **must** be compiled with exactly the same CPU/FPU flags. The Docker builder reads them
by running `make print_cflags` (a target added to the Makefile for micro-ROS).

> **Windows path length.** Some micro-ROS header paths are very long. If the repo sits in a deep folder, the
> compiler cannot open them (`fatal error: … stream_framing_protocol.h: No such file or directory`).
> Clone the repo to a short path such as `C:\roar\ROAR_Rover_Node`.

## 4. ST-Link

The USB programmer/debugger. Connect it to the board's SWD header:

| ST-Link | STM32 |
|---|---|
| SWDIO | PA13 |
| SWCLK | PA14 |
| GND | GND |
| 3.3 V (VDD target sense) | 3.3 V |
| NRST (recommended) | NRST |

Keep the ST-Link firmware up to date: CubeIDE offers the upgrade when needed (Help → ST-LINK Upgrade).

## 5. WSL 2 and Ubuntu 22.04

ROS 2 and the micro-ROS agent are Linux programs. On Windows we run them in **WSL 2**, a real Ubuntu running
inside Windows. Your Windows drives are visible in WSL at `/mnt/c/...`.

**Use Ubuntu 22.04.** ROS 2 Humble is only packaged for 22.04 (Jammy); on 24.04 the install fails.

A native Ubuntu 22.04 install (dual boot) also works and avoids the usbipd step.

## 6. ROS 2 Humble

The robot middleware. On our side we use it to:

- run the micro-ROS agent,
- inspect and test topics (`ros2 topic list / echo / pub / hz`),
- run the team's PC tools.

The **distro must match everywhere**: the micro-ROS library in the firmware, the agent, and the high-level
computer are all **Humble**. Mixing distros causes "agent connects but nothing appears" problems.

## 7. micro-ROS and the micro-ROS Agent

- **micro-ROS client** (inside the firmware) = the `libmicroros.a` static library + our code in `rover/App/Src/microros.c`.
- **micro-ROS Agent** (on the PC) = a program built from `micro_ros_setup`. It talks XRCE-DDS over the serial port and creates the real ROS 2 entities on the board's behalf.

```
ros2 run micro_ros_agent micro_ros_agent serial -b 115200 --dev /dev/ttyUSB0
```

The repo includes `firmware/rover_node/micro_ros_stm32cubemx_utils`, cloned from
`github.com/micro-ROS/micro_ros_stm32cubemx_utils` (branch **humble**). It provides:

- `microros_static_library/libmicroros/`: the **prebuilt** library and headers (committed, so you can build immediately);
- `extra_sources/`: the UART-DMA transport, FreeRTOS allocators and time functions that the Makefile compiles;
- `microros_static_library/library_generation/`: the scripts and `colcon.meta` used to regenerate the library.

## 8. Docker

Only needed to **regenerate** the micro-ROS library, using the official image
`microros/micro_ros_static_library_builder:humble`. The image contains a complete ROS 2 + cross-compiler
environment, so nobody has to install that by hand. Use it when you change `colcon.meta` (e.g. more
publishers) or add custom message types. Script: `scripts/build_microros_lib.sh`.

## 9. usbipd-win

WSL cannot see USB devices by default. `usbipd` (installed with `winget install usbipd`) shares a USB device
from Windows into WSL. After `usbipd attach --wsl --busid <id>`, the adapter appears as `/dev/ttyUSB0`
(CP2102/CH340/FTDI) or `/dev/ttyACM0` (CDC devices). Script: `scripts/usbipd_attach.ps1`.

## 10. USB-to-TTL adapter

The micro-ROS link uses the STM32's **USART2** (PA2 TX, PA3 RX). Connect a 3.3 V USB-UART adapter:

| Adapter | STM32 |
|---|---|
| RX | PA2 (USART2_TX) |
| TX | PA3 (USART2_RX) |
| GND | GND |

TX goes to RX. **Do not** connect the adapter's 5 V pin to the board's 3.3 V rail.
