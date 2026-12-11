# 09 — Wheels & Velocity Control

The rover has one **left** and one **right** drive channel. Each has a motor driver (PWM + direction), a
geared motor and a quadrature encoder. The firmware keeps each side at a commanded speed in rad/s with a PID
loop that runs every 10 ms.

Files: `rover/ECAL/Src/Wheels.c` (motor + encoder driver), `rover/ECAL/Src/VelocityController.c` (PID),
`rover/ECAL/Inc/VelocityController_Config.h` (all constants), `rover/App/Src/app_tasks.c` (`Wheel_SetVelocity` task).

## 1. The control loop in one picture

```mermaid
flowchart LR
    CMD["/Wheel_RadPerSec<br/>target rad/s"] --> CL["clamp ±50 rad/s"]
    CL --> SUM(("error"))
    ENC["encoder counts<br/>(TIM2 / TIM3)"] --> VEL["Δcounts → rad/s"]
    VEL --> SUM
    SUM --> PID["PID<br/>Kp=32 Ki=0 Kd=0"]
    PID --> SAT["clamp ±100 %"]
    SAT --> MOT["Motor_setPWM()<br/>DIR + PWM"]
    MOT --> W[(wheel)]
    W --> ENC
```

## 2. Motor driver (`Motor_t`, `Wheels.c`)

```c
typedef struct {
    TIM_HandleTypeDef *htim;   /* PWM timer      */
    uint32_t channel;          /* PWM channel    */
    GPIO_TypeDef *dir_port;    /* direction pin  */
    uint16_t dir_pin;
} Motor_t;
```

The two instances are in `app_tasks.c`:

| Motor | Timer / channel | DIR pin |
|---|---|---|
| `right_wheel` | `htim14`, CH1 (PA7) | `Right_Wheel_Dir` (PA6) |
| `left_wheel` | `htim8`, CH1 (PC6) | `Left_Wheel_Dir` (PB15) |

- `Motor_Init()` sets the compare value to 0 and starts the PWM.
- `Motor_setPWM(motor, duty)` takes a duty from **−100 to +100 %**:
  1. clamps it to ±100;
  2. reads the timer period (ARR = 1023);
  3. duty ≥ 0 → DIR **low**; duty < 0 → DIR **high**;
  4. sets the compare value to |duty| / 100 × 1023.

## 3. Encoders

### Counting

| Wheel | Timer | Width | Pins |
|---|---|---|---|
| right | TIM2 | 32-bit | PA5 (A), PB3 (B) |
| left | TIM3 | 16-bit | PB4 (A), PC7 (B) |

Both timers are in **encoder mode TI1**: they count both edges of channel A, and channel B gives the direction.
With a 300 PPR encoder that is **600 counts per motor revolution**.

### Counts per wheel revolution

```
counts per wheel revolution = VC_ENCODER_CPR × VC_GEAR_RATIO = 600 × 168 = 100 800
1 count = 2π / 100 800 rad ≈ 0.0000623 rad ≈ 0.0036°
```

### Overflow-safe accumulation (`Wheels_GetEncoderCounts()`)

A hardware counter wraps around: TIM3 goes from 65 535 back to 0. The driver therefore never uses the raw
value directly. Every call it:

1. reads the raw counter;
2. subtracts the previous raw value **in the counter's own width** (`uint16_t` for TIM3, `uint32_t` for TIM2) and casts the result to signed. With modular arithmetic, this gives the correct small step even across a wrap;
3. adds the step to a **64-bit** accumulator, which never overflows in practice.

Example for TIM3: previous = 65 530, now = 4 → (uint16)(4 − 65 530) = 10 → +10 counts, not −65 526.

The accumulators are read by the telemetry with interrupts briefly disabled (`Wheels_ReadAccumulatedCounts()`),
so the micro-ROS task never sees a half-written 64-bit value.

## 4. PID velocity controller (`VC_Update()`)

Called every **10 ms** with the newest accumulated count:

```
Δcounts   = count − previous_count
Δθ        = Δcounts × 2π / (600 × 168)              [rad]
ω_meas    = Δθ / 0.01 s                              [rad/s]
error     = ω_target − ω_meas
integral += error × 0.01        (clamped to ±50)
derivative = (error − previous_error) / 0.01
output    = Kp·error + Ki·integral + Kd·derivative   (clamped to ±100 %)
```

### Constants (`VelocityController_Config.h`)

| Constant | Value | Meaning |
|---|---|---|
| `VC_ENCODER_CPR` | 300 × 2 = 600 | counts per motor revolution (TI1 mode) |
| `VC_GEAR_RATIO` | 168 | gearbox reduction |
| `VC_WHEEL_RADIUS_M` | 0.35 | wheel radius (for reference; not used by the firmware maths) |
| `VC_CONTROL_PERIOD_S` | 0.01 | loop period. **Must match** the task's `vTaskDelayUntil(10 ms)` |
| `VC_MAX_VELOCITY_RAD_S` | 50 | target clamp |
| `VC_MAX_PWM` / `VC_MIN_PWM` | +100 / −100 | output clamp |
| `VC_MAX_INTEGRAL` | 50 | anti-windup clamp |
| `VC_KP`, `VC_KI`, `VC_KD` | 32, 0, 0 | gains (currently a P controller) |

What Kp = 32 means: an error of 1 rad/s gives 32 % PWM. With Ki = 0 there is no integral action, so a small
steady-state error remains under load. That is normal for a pure P controller.

## 5. The wheel task (`Wheel_SetVelocity`, `app_tasks.c`)

Start-up, once:

1. `Wheels_Encoder_Init()` with TIM2 (right), TIM3 (left), ticks per rev = 600 × 168;
2. `Motor_Init()` for both motors;
3. `HAL_TIM_Encoder_Start()` for both encoder timers;
4. `VC_Init()` for both controllers;
5. reads the starting encoder counts so the first speed calculation is not a jump.

Then every 10 ms (`vTaskDelayUntil`, 100 Hz):

1. `VC_SetTargetVelocity()` from `g_left_velocity_cmd` / `g_right_velocity_cmd`;
2. `Wheels_GetEncoderCounts()`;
3. `VC_Update()` for each side → PWM %;
4. `Motor_setPWM()` for each side.

## 6. Tuning procedure

Do this with the rover **lifted** (wheels off the ground) first, then on the ground.

1. **Direction check.** Send `[1.0, 1.0]` on `/Wheel_RadPerSec` ([08 §4](08_ROS_Interface.md#4-test-from-the-command-line)).
   Both wheels must turn **forward** and `data[2]`, `data[3]` of `/wheel_encoder_Rev` must be **positive**.
   - Wheel turns the wrong way → swap the motor wires on that driver.
   - Wheel turns the right way but the measured speed is negative → swap encoder A and B on that side.
   - The speed runs away to full power → motor and encoder signs disagree. This is the same fix as above.
2. **Scale check.** Mark the wheel, command 2π rad/s (1 rev/s), and count turns for 10 s: you should see
   about 10. If not, check `VC_ENCODER_CPR` and `VC_GEAR_RATIO`.
3. **Kp.** Watch `data[2]`/`data[3]` with `ros2 topic echo` (or rqt_plot) while stepping the command
   (0 → 2 → 0 rad/s). Raise Kp until the response is fast without oscillating, then back off about 20 %.
4. **Ki (optional).** If the speed stays below target under load, add a small Ki (start at 1–5). Keep `VC_MAX_INTEGRAL` as the windup limit.
5. **Kd** usually stays 0. Encoder speed at 100 Hz is noisy, and the derivative term amplifies the noise.
6. Rebuild and flash after each change (the gains are compile-time constants).
