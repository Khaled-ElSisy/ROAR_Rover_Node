# 00 — Start Here

Welcome to the rover node. This folder explains **everything** about the firmware that runs on the rover's
STM32 board: what it does, how it was built, how to set up your PC, and how to test each part.

## Reading order

| Step | Read | Why |
|---|---|---|
| 1 | [01 System Overview](01_System_Overview.md) | The big picture first |
| 2 | [02 Tools](02_Tools.md) | What each tool is for, before you install anything |
| 3 | [03 Environment Setup](03_Environment_Setup.md) | Install, build, flash and connect, step by step |
| 4 | [04 Hardware & Pinout](04_Hardware_and_Pinout.md) | Which pin does what, and every timer's frequency |
| 5 | [05 How the Project Was Built](05_How_the_Project_Was_Built.md) | Rebuild the project in your head, from an empty CubeMX file |
| 6 | [06 Firmware Architecture](06_Firmware_Architecture.md) | Layers, tasks and data flow |
| 7 | [07 micro-ROS Integration](07_microROS_Integration.md) and [08 ROS Interface](08_ROS_Interface.md) | How the board talks to ROS 2 |
| 8 | [09](09_Wheels_and_Velocity_Control.md), [10](10_Drill_Subsystem.md), [11](11_IMU_BNO055.md) | One chapter per subsystem |
| 9 | [12 Bring-up & Testing](12_Bringup_and_Testing.md) | Test everything on the real rover |
| — | [13 Troubleshooting](13_Troubleshooting.md), [14 Contributing](14_Contributing.md) | When something breaks, and before you change code |

## Prerequisite knowledge

You do not need to know everything before you start, but you will need:

- **C**: structs, pointers, `volatile`, `static`, header/source files.
- **STM32 basics**: GPIO, timers, UART, ADC, I2C, and what the HAL is.
- **FreeRTOS basics**: what a task, a priority, a delay and a mutex are.
- **ROS 2 basics**: node, topic, publisher, subscriber, message type.

## Glossary

| Term | Meaning |
|---|---|
| **MCU** | Microcontroller. Here: STM32F412RET6. |
| **HAL** | ST's Hardware Abstraction Layer library (`Drivers/STM32F4xx_HAL_Driver`). |
| **CubeMX** | ST's graphical tool that configures pins, clocks and peripherals and generates the init code. |
| **`.ioc`** | The CubeMX project file (`firmware/rover_node/f412_microros.ioc`). |
| **ECAL** | Electronic Component Abstraction Layer: our drivers for external components (wheels, drill, IMU…). |
| **App layer** | Our top layer: FreeRTOS tasks and the micro-ROS node. |
| **FreeRTOS** | The real-time operating system that runs several tasks "at the same time". |
| **micro-ROS** | ROS 2 for microcontrollers. The STM32 becomes a ROS 2 node. |
| **micro-ROS Agent** | A program on the PC that bridges the STM32 (serial) and the ROS 2 network. |
| **XRCE-DDS** | The lightweight protocol micro-ROS uses between the board and the agent. |
| **Topic** | A named ROS 2 data channel (e.g. `/imu`). |
| **QoS** | Quality of Service: reliable (re-send lost data) or best-effort (no re-send). |
| **PWM** | Pulse-width modulation: a square wave whose duty cycle sets the motor power. |
| **Duty cycle** | Percentage of the period the PWM signal is high. |
| **Encoder** | Sensor on a shaft that gives pulses as it turns. |
| **CPR / PPR** | Counts / pulses per revolution of an encoder. |
| **PID** | Proportional-Integral-Derivative controller. |
| **rad/s** | Radians per second: angular speed (1 rev/s = 2π rad/s ≈ 6.28 rad/s). |
| **IMU** | Inertial Measurement Unit (here the BNO055). |
| **Quaternion** | A 4-number way to describe orientation, without the problems of Euler angles. |
| **HX711** | 24-bit ADC chip for load cells. |
| **ACS712** | Hall-effect current sensor chip. |
| **Tare** | Setting the current load-cell reading as zero. |
| **ST-Link** | The USB programmer/debugger for STM32. |
| **USB-TTL adapter** | USB-to-UART converter (CH340, CP210x, FT232…) between the PC and USART2. |
| **WSL** | Windows Subsystem for Linux: Ubuntu inside Windows. |
| **usbipd** | Tool that passes a Windows USB device into WSL. |

## Where is what? (cheat sheet)

| I want to… | Look in |
|---|---|
| change a pin, timer or clock | `firmware/rover_node/f412_microros.ioc` (CubeMX), then regenerate |
| change a topic name or add a topic | `firmware/rover_node/rover/App/Src/microros.c` |
| change task periods, stacks or priorities | `firmware/rover_node/rover/App/Src/app_tasks.c`, `microros.c` |
| tune the wheel PID or wheel constants | `firmware/rover_node/rover/ECAL/Inc/VelocityController_Config.h` |
| change drill PWM / pins | `firmware/rover_node/rover/ECAL/Inc/Drill.h` |
| change servo limits | `firmware/rover_node/rover/ECAL/Inc/Servo.h` |
| change current-sensor constants | `firmware/rover_node/rover/ECAL/Inc/current_sensor.h` |
| change the FreeRTOS heap | `firmware/rover_node/Core/Inc/FreeRTOSConfig.h` (via CubeMX) |
| test a subsystem | [12 Bring-up & Testing](12_Bringup_and_Testing.md) |
