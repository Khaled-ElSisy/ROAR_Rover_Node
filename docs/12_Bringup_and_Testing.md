# 12 — Bring-up & Testing

Do the tests **in order**. Each one builds on the previous one. Every test lists the commands, what you
should see (✅), and what to do if you do not.

All `ros2` commands run in WSL/Ubuntu with ROS 2 sourced, in a second terminal while the agent runs
(`bash scripts/run_agent.sh /dev/ttyUSB0`).

> **Team test tools.** The scripts the team uses on the rover will be added to `scripts/`
> (see [scripts/README.md](../scripts/README.md)). Until then, every test here uses plain `ros2` commands,
> which work on any PC with ROS 2 Humble.

## 0. Safety rules

1. **Lift the rover** (wheels off the ground) for every first wheel test.
2. Keep a hand on the **main power switch / emergency stop** whenever motors can move.
3. Keep hands, cables and tools **away from the drill and auger**. A drill command has **no timeout**: it
   runs until you send `0`.
4. Start every motor test with **small values** (wheels 0.5–1 rad/s, drill duty 150–300).
5. Wheel commands stop by themselves 0.5 s after you stop publishing. Drill commands do not.

## 1. Bring-up checklist

| # | Check | ✅ Expected |
|---|---|---|
| 1 | Board powered, ST-Link connected, firmware flashed ([03 §10](03_Environment_Setup.md#10-flash-and-debug)) | CubeIDE reports "Download verified successfully" |
| 2 | Status LED (PB2) right after reset, agent **not** running | fast blink (toggles every 100 ms) |
| 3 | USB-TTL adapter wired to PA2/PA3/GND and attached to WSL | `ls /dev/ttyUSB*` shows it |
| 4 | Motor drivers powered, wheels lifted, drill clear | – |

## 2. Agent link

```bash
bash scripts/run_agent.sh /dev/ttyUSB0          # terminal 1
ros2 node list                                   # terminal 2
ros2 topic list
```

✅ Agent log: `session established`, then `participant / topic / publisher / subscriber created` lines.
✅ Status LED: **slow blink** (500 ms).
✅ `ros2 node list` → `/stm32_Rover_node`.
✅ `ros2 topic list` contains `/Wheel_RadPerSec`, `/drilling/motors_cmd`, `/wheel_encoder_Rev`, `/imu`, `/drilling/sensor_feedback`.

**Reconnection test:** stop the agent (Ctrl+C). Within about 2 s the LED goes back to **fast blink**. Start the
agent again: the LED returns to slow blink and the topics come back, without resetting the board.

If it does not connect: [13 §4](13_Troubleshooting.md#4-micro-ros-connection).

## 3. Telemetry without motor power

```bash
ros2 topic hz /wheel_encoder_Rev
ros2 topic hz /imu
ros2 topic hz /drilling/sensor_feedback
```

✅ All three ≈ **10 Hz**.

**Wheel encoders:** `ros2 topic echo /wheel_encoder_Rev`, then turn each wheel **by hand** one full turn forward.
✅ `data[0]` (right) or `data[1]` (left) grows by about **6.28** (2π rad) per wheel turn.
✅ The sign is positive for forward. If it is negative, swap that encoder's A and B wires (see [09 §6](09_Wheels_and_Velocity_Control.md#6-tuning-procedure)).

**Drill encoder:** `ros2 topic echo /drilling/sensor_feedback`, then turn the drill output shaft one turn by hand.
✅ `data[1]` changes by about 1.0.

**IMU:** `ros2 topic echo /imu`, then rotate the board / rover slowly.
✅ `orientation` changes; `angular_velocity` is about 0 when still and non-zero while rotating.

## 4. Wheels (rover lifted)

1. **Forward, slow:**
   ```bash
   ros2 topic pub -r 10 /Wheel_RadPerSec std_msgs/msg/Float32MultiArray "{data: [1.0, 1.0]}"
   ```
   ✅ Both wheels turn forward. In another terminal, `ros2 topic echo /wheel_encoder_Rev` shows `data[2]`
   and `data[3]` close to **1.0** (a P controller leaves a small error).
2. **Watchdog:** press Ctrl+C on the publisher.
   ✅ Both wheels stop within about **0.5 s**.
3. **Reverse:** `"{data: [-1.0, -1.0]}"` → ✅ both wheels turn backwards, speeds about −1.0.
4. **Turn on the spot:** `"{data: [1.0, -1.0]}"` → ✅ right forward, left backward.
5. **Step response:** command 2.0 rad/s, then 0. ✅ The speed reaches about 2 within a fraction of a second and
   does not oscillate. If it oscillates, lower `VC_KP` ([09 §6](09_Wheels_and_Velocity_Control.md#6-tuning-procedure)).
6. **Scale:** mark a wheel, command `6.283` rad/s (1 rev/s) for 10 s. ✅ About 10 turns.

Then **on the ground**, in a clear area: repeat 1, 2 and 4 at 0.5–1 rad/s.

## 5. Drill and auger motors

```bash
# drill only, low duty, servo at 90°
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 200, 90]}"
# reverse
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, -200, 90]}"
# auger only
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [200, 0, 90]}"
# STOP
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 0, 90]}"
```

✅ Each motor turns in the expected direction, and reverses with a negative value.
✅ While the drill turns, `/drilling/sensor_feedback` `data[1]` (drill revolutions) keeps changing.
If a motor turns the wrong way, swap its motor wires at the Cytron driver.

## 6. Servo

```bash
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 0, 0]}"
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 0, 90]}"
ros2 topic pub --once /drilling/motors_cmd std_msgs/msg/Int32MultiArray "{data: [0, 0, 180]}"
```

✅ The servo moves to three distinct positions and holds them quietly.
If it buzzes or presses against its end stop, narrow `SERVO_MIN_PULSE_US` / `SERVO_MAX_PULSE_US`
([10 §3](10_Drill_Subsystem.md#3-servo-servoc-servoh)).

## 7. Current sensor

`ros2 topic echo /drilling/sensor_feedback`

1. Motors stopped: note `data[2]` (sensor voltage). Repeat after a reset; it should be about the same.
2. Run the drill at 300, then 600: ✅ `data[2]` moves away from its resting value, and further at the higher duty.

Record the resting value and the values under load in the team's test log. The maths from voltage to
amperes is in [10 §4](10_Drill_Subsystem.md#4-acs712-current-sensor-current_sensorc-current_sensorh).

## 8. Load cell

`ros2 topic echo /drilling/sensor_feedback`, and watch `data[3]`.

1. Start the rover with the **container empty**. ✅ `data[3]` is about 0 after start-up (automatic tare).
2. Put a known mass on it. ✅ `data[3]` changes, and returns to about 0 when you remove the mass.
3. Press the **tare button (PC13)** with a mass on the cell. ✅ `data[3]` returns to about 0.
4. Calibrate to real units with the procedure in [10 §5](10_Drill_Subsystem.md#5-hx711-load-cell). Then check
   with two or three known masses: ✅ the readings match in kg within your required accuracy.

## 9. IMU

1. Rover still for 10 s: ✅ `angular_velocity` ≈ 0 (± a few 0.01 rad/s), `linear_acceleration` ≈ 0.
2. Rotate the rover 90° about the vertical axis: ✅ the orientation quaternion changes smoothly. Convert it to
   yaw with any quaternion tool to check it is about 90°.
3. Drive the wheels at full speed next to the IMU: ✅ the heading does not jump. If it does, the motors
   disturb the magnetometer; move the IMU away from them.

## 10. Endurance test

Drive the rover (teleop) for **30 minutes** while recording:

```bash
ros2 bag record /wheel_encoder_Rev /imu /drilling/sensor_feedback /Wheel_RadPerSec
```

✅ The node stays connected the whole time (status LED slow blink, no `session` messages in the agent log).
✅ `ros2 topic hz /wheel_encoder_Rev` is still ≈ 10 Hz at the end.
✅ In CubeIDE (debug session), `xPortGetFreeHeapSize()` in Live Expressions stays stable and does not keep falling.

## 11. Test log

Keep a short log for every bring-up: date, firmware commit (`git rev-parse --short HEAD`), and for each test
✅/❌, measured values (wheel speeds, current-sensor voltages, load-cell readings) and any change you made.
