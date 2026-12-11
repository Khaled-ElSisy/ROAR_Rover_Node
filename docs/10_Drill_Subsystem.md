# 10 — Drill Subsystem

The drill subsystem collects soil samples. It has:

| Part | Driver file | Interface |
|---|---|---|
| Drill motor + auger motor (Cytron drivers) | `rover/ECAL/Src/Drill.c` | TIM5 PWM + DIR pins |
| Drill encoder | started in `Drill_Init()` | TIM4 encoder mode |
| Sampling servo | `rover/ECAL/Src/Servo.c` | TIM12 PWM, 50 Hz |
| ACS712 current sensor | `rover/ECAL/Src/current_sensor.c` | ADC1 IN4 (PA4) |
| HX711 load cell | `rover/ECAL/Src/hx711.c` | GPIO bit-bang + TIM6 µs timer |

Tasks: `Drill_Sensors_Task` and `Drill_LoadCell_Task` (`rover/App/Src/app_tasks.c`).
Commands arrive on `/drilling/motors_cmd`, and feedback leaves on `/drilling/sensor_feedback` ([08](08_ROS_Interface.md)).

## 1. Drill and auger motors (`Drill.c`, `Drill.h`)

`Drill.h` selects the driver type at compile time:

```c
#define DRILL_CYTRON
//#define DRILL_ROBOCLAW
```

With `DRILL_CYTRON` (the active option):

| Motor | PWM | DIR |
|---|---|---|
| drill | TIM5 CH1 (PA0) | `Drill_DIR` (PC3) |
| auger | TIM5 CH2 (PA1) | `Auger_DIR` (PC2) |

- `Drill_Init()` starts the TIM4 encoder, starts both PWM channels, and initialises the servo.
- `Drill_setDrillDutyCycle(d)` / `Drill_setAugerDutyCycle(d)`:
  1. clamp `d` to −1023 … 1023;
  2. DIR = 1 if `d` is negative, else 0;
  3. compare value = |d| (TIM5 period is 1024 counts, so 1023 ≈ 100 %).

PWM frequency: 100 MHz / (6 × 1024) = **16.28 kHz**.

## 2. Drill encoder

- TIM4 in encoder mode TI1 on PB6/PB7, read every 50 ms by `Drill_Sensors_Task` into `drill_position` (`int16_t`).
- The motor is a goBILDA 5203 Yellow Jacket, 188:1. Its encoder gives 28 counts per motor-shaft turn, so
  `DRILL_ENCODER_PPR = 28 × (63/17)^4 ≈ 5281.1` counts per **output** turn (the derivation is in `Drill.h`).
- Published as `drill_position / 5281.1` = drill output revolutions (`/drilling/sensor_feedback[1]`).

## 3. Servo (`Servo.c`, `Servo.h`)

TIM12: 100 MHz / 200 = 500 kHz → **1 count = 2 µs**; period 10 000 counts = **20 ms (50 Hz)**.

```c
#define SERVO_MIN_PULSE_US      250U    /* timer counts → 0.50 ms */
#define SERVO_CENTER_PULSE_US   725U    /* timer counts → 1.45 ms */
#define SERVO_MAX_PULSE_US      1200U   /* timer counts → 2.40 ms */
```

> The names say `_US`, but because one count is 2 µs, the values are **timer counts**. The real pulse
> widths are twice the number in µs.

`Servo_SetAngle(servo, angle)` maps 0…180° linearly:

```
pulse = minPulse + (maxPulse − minPulse) × angle / 180
0°   → 250 counts (0.50 ms)
90°  → 725 counts (1.45 ms)
180° → 1200 counts (2.40 ms)
```

`Servo_SetPulse()` clamps the pulse to `[minPulse, maxPulse]`, so the servo never gets a pulse outside that range.
If your servo buzzes at the ends, narrow `SERVO_MIN_PULSE_US` / `SERVO_MAX_PULSE_US`.

## 4. ACS712 current sensor (`current_sensor.c`, `current_sensor.h`)

The ACS712 outputs **V_CC/2 at 0 A** and changes by its sensitivity per ampere. The rover uses the
**20 A version, 100 mV/A**. Its output is divided by a 10 kΩ / 20 kΩ divider before the 3.3 V ADC.

| Constant | Value | Meaning |
|---|---|---|
| `CURRENT_SENSOR_ADC_VREF` | 3.3 V | ADC reference |
| `CURRENT_SENSOR_ADC_MAXCOUNT` | 4095 | 12-bit ADC |
| `CURRENT_SENSOR_DIVIDER_GAIN` | 1.5 | undoes the divider |
| `CURRENT_SENSOR_SENSITIVITY` | 0.100 V/A | ACS712-20A |
| `CURRENT_SENSOR_CALIB_SAMPLES` | 500 | |

The conversion from an ADC value to amperes:

```
V_pin    = ADC × 3.3 / 4095
V_sensor = V_pin × 1.5                         (undo the divider)
I        = (V_sensor − V_sensor at 0 A) / 0.100   [A]
```

`CurrentSensor_Init()` averages 100 ADC readings to measure the zero-current offset. Run it with the drill
motors **stopped**. `Drill_Sensors_Task` starts an ADC conversion in interrupt mode (`HAL_ADC_Start_IT()`)
every 50 ms.

## 5. HX711 load cell

Files: `rover/ECAL/Src/hx711.c`, `rover/ECAL/Inc/hx711.h`.

### How it works

The HX711 is a 24-bit ADC with an amplifier for load-cell bridges. It has no I2C or SPI: the MCU **clocks the
data out bit by bit** on two GPIO pins.

| Signal | Pin |
|---|---|
| SCK (clock, output) | PC8 |
| DT (data, input) | PC9 |

`HX711_ReadRaw()`:

1. waits until DT goes low (data ready). If that takes more than **200 ms** (sensor unplugged), it returns 0;
2. sends 24 clock pulses on SCK and reads one bit on DT after each;
3. sends a 25th pulse, which selects channel A with gain 128 for the next reading;
4. sign-extends the 24-bit result to 32 bits.

The µs delays between clock edges use **TIM6** counting at 1 MHz (`HX711_DelayUs()`).

### Values

```
weight = (raw − tare_offset) × scale_factor
```

- `HX711_Init()` sets `tare_offset = 0` and `scale_factor = 1.0`.
- `HX711_Tare(dev, n)` averages `n` raw readings into `tare_offset`.
- `HX711_Calibrate(dev, known_weight, n)` sets `scale_factor = known_weight / (raw average − tare_offset)`.

### The load-cell task (`Drill_LoadCell_Task`)

1. Sets the pins (PC9 = DT, PC8 = SCK) and the timer (TIM6), then calls `HX711_Init()`.
2. Tares with 25 samples at start-up, so **start the rover with the sample container empty**.
3. Every 100 ms:
   - if the **tare button on PC13** is pressed (pin high), it tares again;
   - `drill_current_weight = HX711_GetWeight()`.
4. The value is published as `drill_current_weight / 1000` in `/drilling/sensor_feedback[3]`.

With the default `scale_factor = 1.0`, the published value is the tared raw reading divided by 1000.
To publish a real mass, calibrate.

### Calibration procedure

1. Put the empty container on the load cell and start the rover. The start-up tare zeroes it.
2. In a test build, call `HX711_Calibrate(&drill_load_cell, <known mass in g>, 25)` once, with a known mass
   on the cell (e.g. 500 g), right after `HX711_Tare()` in `Drill_LoadCell_Task`.
3. Read the resulting `drill_load_cell.scale_factor` in CubeIDE Live Expressions.
4. In the normal build, set `drill_load_cell.scale_factor` to that number after `HX711_Init()`. The published
   value is then mass in g / 1000 = **kg**.
5. Check with two or three known masses. Every load cell has its own factor, so repeat this if the cell is replaced.
