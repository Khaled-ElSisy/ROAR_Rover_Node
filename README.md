# ROAR Rover Node

Embedded firmware and documentation for the **ROAR rover node**: an **STM32F412RET6** running
**FreeRTOS** and **micro-ROS** (ROS 2 Humble). It connects the high-level computer to the hardware on
the rover body:

- **2 drive channels** (left / right wheels): PWM + direction to the motor drivers, quadrature encoders, closed-loop **velocity control** (PID, 100 Hz)
- **Drill subsystem**: drill motor and auger motor (Cytron drivers), drill encoder, sampling **servo**, **ACS712** current sensor, **HX711** load cell
- **BNO055 IMU** (orientation, angular velocity, linear acceleration)

Everything the high level needs is exposed as ROS 2 topics over a single UART link.

```mermaid
flowchart LR
    X["High-level computer<br/>ROS 2 Humble<br/>micro-ROS Agent"] <-- "UART 115200<br/>USB-TTL adapter" --> S["STM32F412RET6<br/>FreeRTOS + micro-ROS<br/>(firmware/rover_node)"]
    S -- "PWM TIM14 / TIM8 + DIR" --> W["Left / right<br/>wheel motor drivers"]
    W -. "encoders TIM2 / TIM3" .-> S
    S -- "PWM TIM5 + DIR" --> D["Drill + auger<br/>(Cytron)"]
    D -. "encoder TIM4" .-> S
    S -- "PWM TIM12" --> SV[Servo]
    CS["ACS712"] -- ADC --> S
    LC["HX711 load cell"] -- "GPIO bit-bang" --> S
    IMU["BNO055"] -- I2C1 --> S
```

---

## Repository layout

```
ROAR_Rover_Node/
├── README.md                 ← you are here
├── docs/                     ← the full documentation (start with 00_Start_Here.md)
├── firmware/
│   └── rover_node/           ← STM32CubeIDE / Makefile project (STM32F412RET6)
│       ├── Core/             ← CubeMX-generated init code
│       ├── Drivers/          ← ST HAL + CMSIS
│       ├── Middlewares/      ← FreeRTOS
│       ├── rover/            ← OUR code: App and ECAL layers
│       ├── micro_ros_stm32cubemx_utils/   ← micro-ROS library + transport (humble)
│       ├── f412_microros.ioc ← CubeMX configuration
│       ├── Makefile          ← build script (used by CubeIDE too)
│       └── f412_microros.launch           ← CubeIDE debug/flash configuration
└── scripts/                  ← setup scripts (PC side)
    └── test_gui/             ← team test GUIs: drive the wheels, run the drill, watch telemetry
```

## Quick start (experienced members)

| # | Step | Where |
|---|------|-------|
| 1 | Install **WSL 2 + Ubuntu 22.04** (Windows) | [03 §1](docs/03_Environment_Setup.md#1-wsl-2--ubuntu-2204-windows-only) |
| 2 | `bash scripts/setup_ros2_humble.sh` | WSL |
| 3 | `bash scripts/build_microros_agent.sh` | WSL |
| 4 | Install **STM32CubeIDE** (+ STM32CubeMX if you edit the `.ioc`) | Windows |
| 5 | Clone to a **short path**, e.g. `C:\roar`: `git clone -c core.longpaths=true <repo-url> ROAR_Rover_Node` | Windows |
| 6 | CubeIDE → *File › Import › C/C++ › Existing Code as Makefile Project* → `firmware/rover_node`, name **rover_node**, toolchain **MCU ARM GCC** | CubeIDE |
| 7 | Build (hammer) → `firmware/rover_node/build/f412_microros.elf` | CubeIDE |
| 8 | Flash with ST-Link using `f412_microros.launch` | CubeIDE |
| 9 | Wire the USB-TTL adapter to **PA2 (TX) / PA3 (RX) / GND**; on Windows run `scripts/usbipd_attach.ps1` as admin | Windows |
| 10 | `bash scripts/run_agent.sh /dev/ttyUSB0`, reset the board, then `ros2 topic list` | WSL |

New member? Read the docs in order instead: **[docs/00_Start_Here.md](docs/00_Start_Here.md)**.

## Documentation map

| Chapter | What you learn |
|---|---|
| [00 Start Here](docs/00_Start_Here.md) | Reading order, glossary |
| [01 System Overview](docs/01_System_Overview.md) | What the rover node does and how it fits in the rover |
| [02 Tools](docs/02_Tools.md) | Every tool we use and what it is for |
| [03 Environment Setup](docs/03_Environment_Setup.md) | Step-by-step installation, build and flash |
| [04 Hardware & Pinout](docs/04_Hardware_and_Pinout.md) | Clock, pins, timers, peripherals, wiring |
| [05 How the Project Was Built](docs/05_How_the_Project_Was_Built.md) | From an empty CubeMX project to this firmware, step by step |
| [06 Firmware Architecture](docs/06_Firmware_Architecture.md) | Layers, boot sequence, FreeRTOS tasks, data flow |
| [07 micro-ROS Integration](docs/07_microROS_Integration.md) | Transport, connection state machine, status LED, adding topics |
| [08 ROS Interface](docs/08_ROS_Interface.md) | Every topic: type, rate, units, array layout |
| [09 Wheels & Velocity Control](docs/09_Wheels_and_Velocity_Control.md) | Encoders, PID loop, units, tuning |
| [10 Drill Subsystem](docs/10_Drill_Subsystem.md) | Drill and auger motors, encoder, servo, current sensor, load cell |
| [11 IMU (BNO055)](docs/11_IMU_BNO055.md) | IMU driver and the `sensor_msgs/Imu` message |
| [12 Bring-up & Testing](docs/12_Bringup_and_Testing.md) | Checklists, step-by-step tests for every subsystem, and the team test GUIs |
| [13 Troubleshooting](docs/13_Troubleshooting.md) | Common problems and fixes |
| [14 Contributing](docs/14_Contributing.md) | Conventions and workflow |

## Key facts at a glance

| Item | Value |
|---|---|
| MCU | STM32F412RET6, Cortex-M4F @ 100 MHz (HSI + PLL), 512 KB Flash, 256 KB RAM |
| RTOS | FreeRTOS (CMSIS-RTOS v2 wrapper), heap_4, 60 000 B heap, 1 kHz tick |
| ROS 2 distro | **Humble** (firmware library, agent and PC tools must all match) |
| micro-ROS link | USART2, PA2 = TX, PA3 = RX, 115200 8N1, DMA |
| ROS node name | `stm32_Rover_node` |
| Wheel control | PID velocity loop at 100 Hz, command in rad/s, 500 ms command timeout |
| Telemetry rate | 10 Hz (encoders, IMU, drill feedback) |
| Host OS | Windows 10/11 + WSL 2 Ubuntu 22.04 (or native Ubuntu 22.04) |
| Memory use (debug build, `-Og`) | Flash ≈ 118 KB of 512 KB · static RAM ≈ 164 KB of 256 KB (includes the 60 KB FreeRTOS heap) |

## License

Team code and documentation: [MIT](LICENSE). Third-party parts (ST HAL/CMSIS, FreeRTOS, micro-ROS) keep their own licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the list.
