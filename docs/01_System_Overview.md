# 01 — System Overview

## 1. What the rover node is

The rover node is one STM32F412RET6 board inside the rover body. It does three jobs:

1. **Drives the wheels.** It receives a target speed for the left and right side (rad/s), measures the real
   speed with the encoders, and runs a PID loop 100 times per second to reach the target.
2. **Runs the drill subsystem.** It drives the drill motor and the auger motor, moves the sampling servo,
   and reads the drill encoder, the motor current sensor and the load cell.
3. **Reports the rover's state.** It publishes wheel positions and speeds, IMU data and drill feedback
   10 times per second.

All of this is reachable from ROS 2 as normal topics, because the board itself is a **micro-ROS node**
called `stm32_Rover_node`.

```mermaid
flowchart TB
    subgraph PC["High-level computer (ROS 2 Humble)"]
        N["Navigation / teleop / GUI nodes"]
        A["micro-ROS Agent<br/>(serial)"]
        N <--> A
    end
    subgraph MCU["STM32F412RET6 — rover node"]
        M["micro-ROS task<br/>(publishers, subscribers)"]
        WT["Wheel velocity task<br/>PID @ 100 Hz"]
        DT["Drill sensor tasks"]
        IT["IMU task"]
        M <--> WT
        M <--> DT
        M <--> IT
    end
    A <-- "USART2 115200<br/>USB-TTL adapter" --> M
    WT --> WH["Left / right wheel drivers + encoders"]
    DT --> DR["Drill, auger, servo, ACS712, HX711"]
    IT --> IMU["BNO055 (I2C1)"]
```

## 2. Why micro-ROS?

The high level runs ROS 2. With micro-ROS the STM32 publishes and subscribes to ROS 2 topics directly, so
there is **no custom serial protocol** to write or maintain on either side. Any ROS 2 tool (`ros2 topic echo`,
rqt, rosbag) works with the rover node out of the box.

## 3. Why FreeRTOS?

The node does several things at different speeds: the wheel loop at 100 Hz, telemetry at 10 Hz, the load
cell at 10 Hz, the drill sensors at 20 Hz, and the micro-ROS connection that can block while waiting for the
agent. FreeRTOS gives each job its own **task** with its own period and priority, so a slow job (for example
an I2C read of the IMU) never delays the wheel control loop.

## 4. Why the STM32F412RET6?

- **Enough timers** for this board: 3 encoder timers (TIM2, TIM3, TIM4), 3 PWM timers (TIM5, TIM8, TIM14),
  one servo timer (TIM12) and one microsecond timer (TIM6).
- **A 32-bit timer (TIM2)** for one wheel encoder, so it never wraps in practice.
- **FPU** (Cortex-M4F) for the float PID maths.
- **256 KB RAM**, which micro-ROS needs.
- The same MCU as the arm node, so the team uses one toolchain and one micro-ROS library.

## 5. The rover node and the arm node

The rover has **two separate STM32 boards**. Each board has its own firmware repository and its own serial
link to the high-level computer:

| | Rover node (this repo) | Arm node (separate repo) |
|---|---|---|
| Job | wheels, drill, IMU | robotic arm joints, end effector, science sensors |
| micro-ROS UART | USART2 (PA2 / PA3) | USART6 |
| Node name | `stm32_Rover_node` | its own node |
| Agent | one agent per board, each on its own serial port | |

Run **one micro-ROS agent per board**, each on the serial device of that board
(e.g. `/dev/ttyUSB0` and `/dev/ttyUSB1`).

## 6. Data flow in one sentence per direction

- **Commands (ROS → hardware):** a ROS node publishes wheel speeds on `/Wheel_RadPerSec` or drill commands on
  `/drilling/motors_cmd` → the agent forwards them over UART → the micro-ROS callback stores them → the wheel
  task (or the drill driver directly) applies them to the PWM outputs.
- **Feedback (hardware → ROS):** the sensor tasks read encoders, IMU, current sensor and load cell into shared
  variables → the micro-ROS task publishes them on `/wheel_encoder_Rev`, `/imu` and `/drilling/sensor_feedback`
  every 100 ms.
