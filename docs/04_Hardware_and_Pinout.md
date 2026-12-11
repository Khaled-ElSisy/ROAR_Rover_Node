# 04 — Hardware & Pinout

Everything in this chapter comes from `firmware/rover_node/f412_microros.ioc` and the generated files in
`firmware/rover_node/Core/Src/`. If you change the `.ioc`, update this chapter.

## 1. Microcontroller

| Item | Value |
|---|---|
| Part | STM32F412RET6 (LQFP64) |
| Core | ARM Cortex-M4F (single-precision FPU) |
| Flash / RAM | 512 KB / 256 KB |
| Supply / logic level | 3.3 V |

## 2. Clock tree

Set in `SystemClock_Config()` (`Core/Src/main.c`):

```
HSI 16 MHz ──► /M=8 ──► 2 MHz ──► ×N=100 ──► 200 MHz ──► /P=2 ──► SYSCLK = 100 MHz
                                                                   ├─ AHB  /1  → HCLK 100 MHz
                                                                   ├─ APB1 /2  → 50 MHz  (APB1 timers ×2 → 100 MHz)
                                                                   └─ APB2 /1  → 100 MHz (APB2 timers → 100 MHz)
```

- The **internal HSI oscillator** is used, not an external crystal. HSI is accurate to about ±1 %. That is fine for UART at 115200 baud and for the control loops.
- **Every timer on this board counts at 100 MHz** before its prescaler: APB1 timers get ×2 because the APB1 prescaler is not 1. This is used in all the frequency calculations below.
- The HAL time base uses **TIM1** (`stm32f4xx_hal_timebase_tim.c`), because FreeRTOS uses SysTick.

## 3. Pin map

| Pin | Function (CubeMX) | Label in code | Used for |
|---|---|---|---|
| PA0 | TIM5_CH1 (PWM) | `Drill_PWM` | Drill motor speed |
| PA1 | TIM5_CH2 (PWM) | `Auger_PWM` | Auger motor speed |
| PA2 | USART2_TX | `uros_Tx` | **micro-ROS link** → adapter RX |
| PA3 | USART2_RX | `uros_Rx` | **micro-ROS link** ← adapter TX |
| PA4 | ADC1_IN4 | `Current_Sensor` | ACS712 output (through a 10 k / 20 k divider) |
| PA5 | TIM2_CH1 (encoder) | `Right_Wheel_CHA` | Right wheel encoder A |
| PA6 | GPIO output | `Right_Wheel_Dir` | Right wheel direction |
| PA7 | TIM14_CH1 (PWM) | `Right_WheelPWM` | Right wheel speed |
| PA9 | USART1_TX | `Roboclaw_Tx` | Reserved for a RoboClaw (not used by the current code) |
| PA10 | USART1_RX | `Roboclaw_Rx` | Reserved for a RoboClaw (not used by the current code) |
| PA13 / PA14 | SWDIO / SWCLK | – | ST-Link |
| PB2 | GPIO output | – | **Status LED** (micro-ROS state) |
| PB3 | TIM2_CH2 (encoder) | `Right_Wheel_CHB` | Right wheel encoder B |
| PB4 | TIM3_CH1 (encoder) | `Left_Wheel_CHA` | Left wheel encoder A |
| PB6 | TIM4_CH1 (encoder) | `Drill_EN_CHA` | Drill encoder A |
| PB7 | TIM4_CH2 (encoder) | `Drill_EN_CHB` | Drill encoder B |
| PB8 | I2C1_SCL | – | BNO055 SCL |
| PB9 | I2C1_SDA | – | BNO055 SDA |
| PB14 | TIM12_CH1 (PWM) | – | Drill sampling servo |
| PB15 | GPIO output | `Left_Wheel_Dir` | Left wheel direction |
| PC2 | GPIO output | `Auger_DIR` | Auger direction |
| PC3 | GPIO output | `Drill_DIR` | Drill direction |
| PC4 | GPIO output | – | Configured, not used by the current code |
| PC6 | TIM8_CH1 (PWM) | `WheelPWM` | Left wheel speed |
| PC7 | TIM3_CH2 (encoder) | `Left_Wheel_CHB` | Left wheel encoder B |
| PC8 | GPIO output | `LoadCell_SCK` | HX711 clock |
| PC9 | GPIO input | `LoadCell_DT` | HX711 data |
| PC13 | GPIO input, pull-down | – | Load-cell **tare button** (to 3.3 V) |
| PH0 / PH1 | OSC_IN / OSC_OUT | – | Not used as a clock source (HSI is used) |

> `Adafruit_BNO055.h` defines a reset pin (PA15), but the pin is not configured in CubeMX and the driver does
> not use it. The BNO055 is reset by software over I2C.

## 4. Peripheral summary

### Timers (`Core/Src/tim.c`)

Timer clock = 100 MHz for every timer (see §2). Frequency = 100 MHz / ((PSC + 1) × (ARR + 1)).

| Timer | Mode | PSC | ARR | Result | Used for |
|---|---|---|---|---|---|
| TIM2 (32-bit) | Encoder, TI1 | 0 | 4 294 967 295 | counts both edges of channel A | Right wheel encoder |
| TIM3 (16-bit) | Encoder, TI1 | 0 | 65 535 | counts both edges of channel A | Left wheel encoder |
| TIM4 (16-bit) | Encoder, TI1 | 0 | 65 535 | counts both edges of channel A | Drill encoder |
| TIM5 | PWM CH1, CH2 | 5 | 1023 | **16.28 kHz**, 1024 steps | Drill and auger motors |
| TIM6 | Base (no output) | 99 | 65 535 | **1 MHz** → 1 µs per count | HX711 microsecond delays |
| TIM8 | PWM CH1 | 5 | 1023 | **16.28 kHz**, 1024 steps | Left wheel motor |
| TIM12 | PWM CH1 | 199 | 9999 | **50 Hz** (20 ms), 2 µs per count | Servo |
| TIM14 | PWM CH1 | 5 | 1023 | **16.28 kHz**, 1024 steps | Right wheel motor |
| TIM1 | HAL time base | – | – | 1 kHz | `HAL_GetTick()`, `HAL_Delay()` |

Why these numbers:

- **16.28 kHz PWM** is above the audible range, so the motors do not whine, and 1024 steps give a fine speed resolution.
- **Encoder mode TI1** counts the rising and falling edges of channel A only, so a 300 PPR encoder gives **600 counts per motor revolution**. This is the `VC_ENCODER_CPR (300.0f*2.0f)` in `VelocityController_Config.h`.
- **TIM12 at 2 µs per count:** the servo values in `Servo.h` (`SERVO_MIN_PULSE_US 250`, `SERVO_MAX_PULSE_US 1200`) are **timer counts**, so the real pulse widths are 0.5 ms … 2.4 ms.

### UARTs (`Core/Src/usart.c`)

| UART | Pins | Baud | DMA | Used for |
|---|---|---|---|---|
| USART2 | PA2 TX, PA3 RX | 115200 8N1 | RX DMA1 Stream5, TX DMA1 Stream6 | micro-ROS |
| USART1 | PA9 TX, PA10 RX | 115200 8N1 | RX DMA2 Stream2, TX DMA2 Stream7 | Reserved (not used by the code) |

### ADC (`Core/Src/adc.c`)

- ADC1, channel 4 (PA4), 12-bit, single conversion, software trigger.
- ADC clock = APB2 / 4 = 25 MHz; sampling time 3 cycles.
- ADC interrupt enabled (priority 5).

### I2C (`Core/Src/i2c.c`)

- I2C1, PB8 = SCL, PB9 = SDA, **100 kHz** standard mode.
- One device: BNO055 at 7-bit address **0x28** (the driver uses the 8-bit form 0x50).

### Interrupt priorities (NVIC)

All peripheral interrupts run at **priority 5**: ADC, USART1, USART2, DMA1 Stream5/6, DMA2 Stream2/7, and the TIM1 time base.
PendSV and SysTick are at 15 (lowest), as FreeRTOS requires. Priority 5 is the highest priority from which
FreeRTOS API functions (`...FromISR`) may still be called.

## 5. FreeRTOS settings (`Core/Inc/FreeRTOSConfig.h`)

| Setting | Value |
|---|---|
| Interface | CMSIS-RTOS v2 |
| `configTOTAL_HEAP_SIZE` | 60 000 bytes (heap_4) |
| `configTICK_RATE_HZ` | 1000 (1 tick = 1 ms) |
| `configMAX_PRIORITIES` | 56 |
| `configUSE_TIMERS` | 1 |
| CubeMX default task | `defaultTask`, 3000 words, `osPriorityNormal`, empty loop |

## 6. Wiring per device

### micro-ROS link (USB-TTL adapter, 3.3 V logic)

| Adapter | STM32 |
|---|---|
| RX | PA2 |
| TX | PA3 |
| GND | GND |

### Wheel motor drivers (PWM + direction)

| Signal | Right wheel | Left wheel |
|---|---|---|
| PWM | PA7 (TIM14_CH1) | PC6 (TIM8_CH1) |
| DIR | PA6 | PB15 |
| Encoder A | PA5 (TIM2_CH1) | PB4 (TIM3_CH1) |
| Encoder B | PB3 (TIM2_CH2) | PC7 (TIM3_CH2) |

Direction logic (`Motor_setPWM()`, `rover/ECAL/Src/Wheels.c`): positive command → DIR **low**;
negative command → DIR **high**. If a wheel turns the wrong way, swap the motor wires (or the DIR logic on the
driver). Then check the encoder sign, see [09](09_Wheels_and_Velocity_Control.md).

### Drill subsystem

| Device | Signal | STM32 |
|---|---|---|
| Drill motor (Cytron) | PWM / DIR | PA0 (TIM5_CH1) / PC3 |
| Auger motor (Cytron) | PWM / DIR | PA1 (TIM5_CH2) / PC2 |
| Drill encoder | A / B | PB6 / PB7 (TIM4) |
| Servo | signal | PB14 (TIM12_CH1) |
| ACS712 current sensor | OUT (through divider) | PA4 (ADC1_IN4) |
| HX711 | SCK / DT | PC8 / PC9 |
| Tare button | to 3.3 V | PC13 (internal pull-down) |

The ACS712 output can reach 5 V, so it goes through a **10 kΩ / 20 kΩ divider** before PA4. The firmware
multiplies by 1.5 to undo it (`CURRENT_SENSOR_DIVIDER_GAIN` in `current_sensor.h`).

### IMU

| BNO055 | STM32 |
|---|---|
| SCL | PB8 |
| SDA | PB9 |
| VIN / GND | 3.3 V / GND |
| ADR | low (address 0x28) |
