# 08 — ROS Interface

Node name: **`/stm32_Rover_node`**. Everything below is defined in `rover/App/Src/microros.c`
(`microros_create_entities()` and the publish functions).

## 1. Topic summary

| Topic | Direction | Type | QoS | Rate |
|---|---|---|---|---|
| `/Wheel_RadPerSec` | **command** → rover | `std_msgs/Float32MultiArray` | best-effort | as sent; keep sending (500 ms timeout) |
| `/drilling/motors_cmd` | **command** → rover | `std_msgs/Int32MultiArray` | best-effort | as sent |
| `/wheel_encoder_Rev` | feedback ← rover | `std_msgs/Float64MultiArray` | reliable | 10 Hz |
| `/imu` | feedback ← rover | `sensor_msgs/Imu` | reliable | 10 Hz |
| `/drilling/sensor_feedback` | feedback ← rover | `std_msgs/Float32MultiArray` | reliable | 10 Hz |
| `/load_cell_topic` | feedback ← rover | `std_msgs/Int32` | reliable | the publisher is created, but no message is published |

The weight from the load cell is published inside `/drilling/sensor_feedback` (index 3).

## 2. Commands

### `/Wheel_RadPerSec` (`Float32MultiArray`, at least 2 elements)

| Index | Meaning | Unit | Limits |
|---|---|---|---|
| `data[0]` | **right** wheel target speed | rad/s at the wheel (gearbox output) | clamped to ±50 rad/s |
| `data[1]` | **left** wheel target speed | rad/s at the wheel | clamped to ±50 rad/s |

- Messages with fewer than 2 elements are ignored.
- Positive = the direction in which the DIR pin is low (see [04 §6](04_Hardware_and_Pinout.md#6-wiring-per-device)).
- If no new message arrives for **500 ms**, both targets go to 0 (command watchdog, [07 §6](07_microROS_Integration.md#6-the-connection-state-machine)).
- To convert from linear speed: ω [rad/s] = v [m/s] / r [m]. `VelocityController_Config.h` lists `VC_WHEEL_RADIUS_M 0.35`; the firmware itself works in rad/s only.

### `/drilling/motors_cmd` (`Int32MultiArray`, **3 elements required**)

| Index | Meaning | Range | Sign |
|---|---|---|---|
| `data[0]` | **auger** motor duty | −1023 … 1023 (clamped) | negative = DIR pin high (reverse) |
| `data[1]` | **drill** motor duty | −1023 … 1023 (clamped) | negative = DIR pin high (reverse) |
| `data[2]` | servo angle | 0 … 180 degrees | |

- 1023 = 100 % PWM (the timer period is 1024 counts).
- Always send **all three values**.
- There is **no timeout** on drill commands: the motors keep the last command. Send `[0, 0, <angle>]` to stop them.

## 3. Feedback

### `/wheel_encoder_Rev` (`Float64MultiArray`, 5 elements)

| Index | Meaning | Unit | Source |
|---|---|---|---|
| `data[0]` | right wheel position | rad (accumulated since start-up) | encoder counts / (600 × 168) × 2π |
| `data[1]` | left wheel position | rad | same, left encoder |
| `data[2]` | right wheel measured speed | rad/s | `right_controller.measured_velocity` |
| `data[3]` | left wheel measured speed | rad/s | `left_controller.measured_velocity` |
| `data[4]` | time stamp | s | `rmw_uros_epoch_nanos()` / 1e9 |

> The firmware does not call a time-synchronisation function (`rmw_uros_sync_session()`), so the time stamp
> is the board's own clock (time since start-up), not ROS time.

### `/imu` (`sensor_msgs/Imu`)

| Field | Content | Unit |
|---|---|---|
| `header.frame_id` | `imu_link` | |
| `header.stamp` | `rmw_uros_epoch_nanos()` (board time, see above) | |
| `orientation` (x, y, z, w) | BNO055 fused quaternion (NDOF mode) | – |
| `angular_velocity` (x, y, z) | gyroscope, converted from deg/s | rad/s |
| `linear_acceleration` (x, y, z) | BNO055 **linear** acceleration (gravity removed) | m/s² |
| covariances | 0 (not set) | |

### `/drilling/sensor_feedback` (`Float32MultiArray`, 4 elements)

| Index | Variable in the code | Meaning |
|---|---|---|
| `data[0]` | `drill_auger_current` | auger motor current |
| `data[1]` | `drill_position / DRILL_ENCODER_PPR` | drill output revolutions (TIM4 count / 5281.1) |
| `data[2]` | `drill_current_sensor.v_out` | current-sensor voltage |
| `data[3]` | `drill_current_weight / 1000` | load-cell value / 1000 (see [10 §5](10_Drill_Subsystem.md#5-hx711-load-cell)) |

## 4. Test from the command line

Run these in a WSL terminal with ROS 2 sourced, while the agent is connected.

```bash
# discover
ros2 node list                              # /stm32_Rover_node
ros2 topic list
ros2 topic info /Wheel_RadPerSec --verbose  # shows the best-effort QoS

# watch feedback
ros2 topic echo /wheel_encoder_Rev
ros2 topic echo /imu
ros2 topic echo /drilling/sensor_feedback
ros2 topic hz /wheel_encoder_Rev            # ≈ 10 Hz

# wheels: 1 rad/s forward on both sides, sent 10 times per second (Ctrl+C to stop → wheels stop after 0.5 s)
ros2 topic pub -r 10 /Wheel_RadPerSec std_msgs/msg/Float32MultiArray "{data: [1.0, 1.0]}"

# turn on the spot: right forward, left backward
ros2 topic pub -r 10 /Wheel_RadPerSec std_msgs/msg/Float32MultiArray "{data: [1.0, -1.0]}"

# drill: auger off, drill at ~30 %, servo to 90°
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 300, 90]}"

# drill: stop both motors, servo back to 0°
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 0, 0]}"
```

The full, step-by-step test procedure for each subsystem is in [12 Bring-up & Testing](12_Bringup_and_Testing.md).
