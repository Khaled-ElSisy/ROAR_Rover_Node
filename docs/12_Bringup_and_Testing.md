# 12 — Bring-up & Testing

Do the tests **in order**. Each one builds on the previous one. Every test lists the commands, what you
should see (✅), and what to do if you do not.

All `ros2` commands run in WSL/Ubuntu with ROS 2 sourced, in a second terminal while the agent runs
(`bash scripts/run_agent.sh /dev/ttyUSB0`).

> **Two ways to test.** Sections 2–10 use plain `ros2` commands, which work on any PC with ROS 2 Humble and
> show exactly what is sent. Once those pass, the team's GUIs in `scripts/test_gui/` are faster for
> day-to-day driving and drilling ([§12](#12-team-test-guis)).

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

## 12. Team test GUIs

Three windows the team used last season ([scripts/README.md](../scripts/README.md)). They send the same
messages as the commands above, so do sections 2–6 first and use the GUIs once the basics work.

**Setup, once:**

```bash
sudo apt install -y python3-tk python3-pyqt5
```

**Every time:** terminal 1 runs the agent (`bash scripts/run_agent.sh /dev/ttyUSB0`). In terminal 2:

```bash
source /opt/ros/humble/setup.bash
python3 scripts/test_gui/roar_rover_gui.py        # or one of the other two
```

On WSL the window opens through WSLg (Windows 11). If no window appears, see
[13 Troubleshooting](13_Troubleshooting.md).

### 12.1 `roar_rover_gui.py`: rover and drill together (main tool)

ROS node name: `combined_system_node`. The window has two panels.

**Rover panel (top):**

| Control | What it does |
|---|---|
| Right / Left wheel sliders | Target speed per wheel, **−2 … +2 rad/s**. The value is sent on `/Wheel_RadPerSec` as `[right, left]` **every 50 ms (20 Hz)**, even if you do not touch anything. |
| Linear (m/s) + Angular (rad/s) → **Send Drive Command** | Converts a body speed into wheel speeds and moves the sliders. Uses wheel base **0.8 m** and wheel radius **0.3 m** (hard-coded in the script): `right = (v + ω·0.8/2) / 0.3`, `left = (v − ω·0.8/2) / 0.3`, then clamps each to ±2 rad/s. |
| **EMERGENCY STOP** or the **Space** key | Sets both wheels to 0, sends `[0, 0]` at once, and resets all drill sliders to 0. |
| Encoder / IMU labels | Live values from `/wheel_encoder_Rev` (position and speed per wheel, board time) and `/imu` (quaternion, gyro, accel). |

**Drill panel (bottom):** sent on `/drilling/motors_cmd` as `[index 0, index 1, servo]` **every 200 ms (5 Hz)**.

| GUI row | Array index | Range | Firmware action |
|---|---|---|---|
| Platform motor | `data[0]` | −1023 … 1023 | `Drill_setAugerDutyCycle()` → TIM5 CH2 (PA1), DIR PC2 |
| Auger motor | `data[1]` | −1023 … 1023 | `Drill_setDrillDutyCycle()` → TIM5 CH1 (PA0), DIR PC3 |
| Servo Angle | `data[2]` | 0 … 180° | `Servo_SetAngle()` on TIM12 CH1 (PB14) |

> **Naming:** the GUI and the firmware use different names for the first two motors. The GUI's
> "Platform motor" is the one the firmware calls *auger*, and the GUI's "Auger motor" is the one the firmware
> calls *drill*. Go by the index and the pin, not by the label, and check on the rover which physical motor
> each slider moves before drilling.

Each row has a **STOP** button (sets that slider to 0). **RESET ALL DRILL MOTORS** sets all three to 0.
Note that "0" for the servo means **0°**, not "off": reset moves the servo to its 0° end.

**Test with it:**

1. Rover lifted. Start the GUI. ✅ Encoder and IMU labels update about 10 times a second.
2. Right slider to 0.5. ✅ Only the right wheel turns forward; its velocity label shows about 0.5.
   Repeat for the left wheel.
3. Linear 0.3, Angular 0 → Send Drive Command. ✅ Both sliders go to 1.0 and both wheels turn forward.
4. Linear 0, Angular 0.5 → Send. ✅ Sliders ≈ +0.67 / −0.67, the rover turns on the spot.
5. Press **Space**. ✅ Wheels stop at once, drill sliders return to 0.
6. **Close the window** while the wheels turn. ✅ The wheels stop within 0.5 s (firmware watchdog,
   because the 20 Hz messages stop).
7. Drill slider "Auger motor" to 200 → ✅ the drill turns and `ros2 topic echo /drilling/sensor_feedback`
   `data[1]` keeps changing. STOP. Repeat with −200 and with the "Platform motor" row.
8. Servo slider to 90, then 180. ✅ The servo moves and holds.

> **Drill motors keep running if the GUI dies.** The firmware has no timeout on drill commands, so if the
> GUI crashes or the PC disconnects while a drill slider is not 0, the motor keeps its last duty. Keep a
> hand on the power switch. Closing the window normally is not enough to stop a drill motor: set the
> sliders to 0 first.

### 12.2 `rover_gui_node.py`: wheels only (PyQt5)

ROS node name: `rover_gui_node`. Same rover controls as 12.1, with these differences:

- Wheel targets are spin boxes with a range of **±30 rad/s** (step 0.5). Type a value, then press
  **Publish Velocities**: the value is only sent after you press the button.
- **Send Drive Command** uses the same 0.8 m / 0.3 m formula but does **not** clamp.
- It publishes at 20 Hz and **prints every command to the terminal** (`right left`), which is useful as a log.
- **EMERGENCY STOP (Space)** zeroes everything. **Reset Emergency Stop** only clears a flag; commands are
  not blocked while the stop is active, so the next button press drives again.

Use it for higher-speed wheel tests and PID tuning ([09 §6](09_Wheels_and_Velocity_Control.md#6-tuning-procedure)),
starting **with the rover lifted**.

### 12.3 `drill_publisher_gui.py`: drill only

ROS node name: `motor_command_gui`. The drill panel of 12.1 on its own (Platform motor, Auger motor,
Servo Angle, STOP buttons, RESET ALL), publishing `/drilling/motors_cmd` at 5 Hz. Use it on a drilling test
stand without the wheels, or from a second PC while someone else drives.

> Run only **one** tool that publishes `/drilling/motors_cmd` at a time (12.1 or 12.3). Two publishers fight:
> the firmware applies whichever message arrived last.

### 12.4 Things to know about the scripts

- They are kept **as the team used them**. Two of them (`roar_rover_gui.py`, `drill_publisher_gui.py`)
  contain an older version commented out at the top. The active code is the second half of each file.
- The 0.8 m wheel base and 0.3 m wheel radius are written in the scripts. If the rover changes, edit them
  in `on_send_diff_drive()`.
- The GUIs show the encoder `timestamp` as board time since start-up, not ROS time.
