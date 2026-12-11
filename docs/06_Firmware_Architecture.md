# 06 — Firmware Architecture

## 1. Layered design

```mermaid
flowchart TB
    subgraph APP["App layer — rover/App"]
        AM["app_main.c<br/>App_Main_Init()"]
        AT["app_tasks.c<br/>IMU, wheel, drill tasks"]
        MR["microros.c<br/>node, topics, state machine, LED"]
    end
    subgraph ECAL["ECAL — rover/ECAL"]
        W["Wheels"]
        VC["VelocityController"]
        D["Drill"]
        S["Servo"]
        CS["current_sensor"]
        HX["hx711"]
        BNO["Adafruit_BNO055"]
    end
    subgraph CORE["CubeMX layer — Core/"]
        HAL["MX_xxx_Init(), handles (htim2, huart2, hi2c1…)"]
    end
    subgraph LIB["Libraries"]
        STHAL["ST HAL / CMSIS"]
        RTOS["FreeRTOS"]
        UROS["micro-ROS"]
    end
    APP --> ECAL --> CORE --> STHAL
    APP --> RTOS
    MR --> UROS
```

| Layer | Folder | Job | Knows about |
|---|---|---|---|
| **App** | `rover/App` | *What* the rover node does: tasks, topics, timing | ECAL drivers, FreeRTOS, micro-ROS |
| **ECAL** | `rover/ECAL` | *How* each external component is driven: motor, encoder, servo, sensor | HAL handles from `Core/` |
| **Core** | `Core/` | CubeMX-generated peripheral setup | ST HAL |

Rule: the App layer decides *when* and *what*; the ECAL drivers decide *how*. For example, the wheel task
decides the speed every 10 ms; `Motor_setPWM()` knows how to turn a speed into a compare value and a DIR pin.

## 2. Folder tree

```
firmware/rover_node/
├── Core/
│   ├── Inc/  main.h (pin labels), FreeRTOSConfig.h, tim.h, usart.h, adc.h, i2c.h …
│   └── Src/  main.c, freertos.c, tim.c, usart.c, adc.c, i2c.c, gpio.c, dma.c, stm32f4xx_it.c …
├── rover/
│   ├── App/
│   │   ├── Inc/  app_main.h, app_tasks.h, microros.h
│   │   └── Src/  app_main.c, app_tasks.c, microros.c
│   └── ECAL/
│       ├── Inc/  Wheels.h, VelocityController.h, VelocityController_Config.h, Drill.h, Servo.h,
│       │         current_sensor.h, hx711.h, Adafruit_BNO055.h
│       └── Src/  the matching .c files
├── micro_ros_stm32cubemx_utils/   micro-ROS library + transport
├── Drivers/ Middlewares/          ST HAL, CMSIS, FreeRTOS
├── f412_microros.ioc  Makefile  STM32F412XX_FLASH.ld  startup_stm32f412rx.s  f412_microros.launch
```

## 3. Boot sequence

```mermaid
sequenceDiagram
    participant R as Reset
    participant M as main()
    participant A as App_Main_Init()
    participant K as FreeRTOS
    R->>M: startup_stm32f412rx.s → main()
    M->>M: HAL_Init(), SystemClock_Config() (100 MHz)
    M->>M: MX_GPIO, DMA, USART2, TIM3, USART1, I2C1, TIM8, TIM14, TIM2, ADC1, TIM4, TIM5, TIM6, TIM12 init
    M->>A: App_Main_Init()
    A->>A: App_microROS_Task_Create(): microROS_Task, LED_status
    A->>A: App_Tasks_Create(): IMUMutex, DrillSensors, DrillLoadCell, IMU_Task, Wheel_SetVelocity
    M->>K: osKernelInitialize(), MX_FREERTOS_Init() (defaultTask), osKernelStart()
    K-->>K: scheduler runs all tasks
```

Each task does its own driver initialisation in its first lines (e.g. `Wheel_SetVelocity` starts the PWM and
the encoder timers), so the hardware is only touched once the scheduler is running.

## 4. FreeRTOS tasks

| Task (name) | Function | File | Stack (words) | Priority | Period | Job |
|---|---|---|---|---|---|---|
| `microROS_Task` | `microros_task` | `microros.c` | 3072 | 3 | 100 ms when connected | Agent connection, subscriptions, publishes all telemetry |
| `LED_status` | `LED_Status_Task` | `microros.c` | 256 | 3 | 100–1500 ms | Blinks PB2 according to the micro-ROS state |
| `IMU_Task` | `IMU_Task` | `app_tasks.c` | 1024 | 2 | 100 ms | Reads the BNO055 into `g_bno055_data` |
| `Wheel_SetVelocity` | `Wheel_SetVelocity` | `app_tasks.c` | 1024 | 2 | **10 ms** | Encoders → PID → wheel PWM |
| `DrillSensors` | `Drill_Sensors_Task` | `app_tasks.c` | 512 | 2 | 50 ms | Drill init, current-sensor ADC start, reads drill encoder |
| `DrillLoadCell` | `Drill_LoadCell_Task` | `app_tasks.c` | 512 | 2 | 100 ms | HX711 weight, tare button |
| `defaultTask` | `StartDefaultTask` | `Core/Src/freertos.c` | 3000 | normal (24) | 1 ms | CubeMX default, empty loop |

Stack sizes in `xTaskCreate()` are in **words** (4 bytes), so 3072 words = 12 KB.

> In FreeRTOS a **higher number = higher priority**. The `xTaskCreate()` priorities 2 and 3 are low compared
> with the CMSIS `defaultTask` (24, `osPriorityNormal`). The `defaultTask` only sleeps (`osDelay(1)`), so it
> does not take CPU time from the others.

## 5. Inter-task communication

### Mutexes

| Mutex | Protects | Writer | Reader |
|---|---|---|---|
| `IMUMutex` | `g_bno055_data` (quaternion, gyro, linear acceleration) | `IMU_Task` | `microros_task` (publishes `/imu`) |

Both sides wait at most **5 ms** for the mutex. If it is busy, the reader keeps the previous values.

### Shared variables (written by one task, read by another)

| Variable | Type | Written by | Read by |
|---|---|---|---|
| `g_right_velocity_cmd`, `g_left_velocity_cmd` | `volatile float`, rad/s | `/Wheel_RadPerSec` callback, command watchdog | `Wheel_SetVelocity` |
| `g_last_cmd_time` | `volatile TickType_t` | `/Wheel_RadPerSec` callback | command watchdog |
| `left_controller`, `right_controller` | `VelocityController_t` | `Wheel_SetVelocity` | `microros_task` (measured velocity) |
| wheel encoder accumulators | `int64_t` (static in `Wheels.c`) | `Wheel_SetVelocity` | `microros_task` (read with interrupts disabled) |
| `drill_position` | `int16_t` | `Drill_Sensors_Task` | `microros_task` |
| `drill_current_weight` | `float` | `Drill_LoadCell_Task` | `microros_task` |
| `microros_state` | enum | `microros_task` | `LED_Status_Task` |

## 6. Data flow

### Command path (ROS → wheels)

```mermaid
sequenceDiagram
    participant H as High level
    participant A as Agent
    participant M as microros_task
    participant W as Wheel_SetVelocity (10 ms)
    participant HW as Motor driver
    H->>A: /Wheel_RadPerSec [right, left] rad/s
    A->>M: XRCE-DDS over USART2
    M->>M: Wheel_Velocity_callback(): store g_right/g_left_velocity_cmd, g_last_cmd_time
    loop every 10 ms
        W->>W: VC_SetTargetVelocity() (clamped to ±50 rad/s)
        W->>W: Wheels_GetEncoderCounts() → VC_Update() → PWM %
        W->>HW: Motor_setPWM(): DIR pin + compare value
    end
    M->>M: no command for 500 ms → targets set to 0
```

### Command path (ROS → drill)

`/drilling/motors_cmd` → `drill_motorsCmd_callback()` → **directly** `Drill_setAugerDutyCycle()`,
`Drill_setDrillDutyCycle()` and `Servo_SetAngle()`. There is no drill task in between, and no timeout: the drill
keeps the last command until a new one arrives.

### Feedback path (sensors → ROS)

Every 100 ms, while connected, `microros_task` publishes:

1. `/wheel_encoder_Rev`: wheel positions from the encoder accumulators, and speeds from the controllers;
2. `/imu`: a copy of `g_bno055_data`, taken under `IMUMutex`;
3. `/drilling/sensor_feedback`: drill variables.

## 7. Timing and priorities: design reasoning

- **The wheel loop runs at 100 Hz** with `vTaskDelayUntil()`, so the period does not drift. The PID uses
  `VC_CONTROL_PERIOD_S = 0.01 s`; if you change the task period, change this constant too.
- **Telemetry runs at 10 Hz**, enough for navigation and odometry display and light on the 115200-baud link.
- **micro-ROS has the highest priority (3)**, so incoming commands are handled quickly. Its loop sleeps with
  `vTaskDelayUntil()` most of the time, so lower-priority tasks still run.
- **The IMU and HX711 drivers block** (I2C reads; bit-banged HX711 with µs busy-waits). They run in their own
  tasks so they never delay the wheel loop for long.

## 8. How to add a new task

1. Write the task function in `rover/App/Src/app_tasks.c`:
   ```c
   void My_Task(void *argument)
   {
       /* init the drivers this task uses */
       TickType_t last = xTaskGetTickCount();
       for (;;)
       {
           /* work */
           vTaskDelayUntil(&last, pdMS_TO_TICKS(20));   /* 50 Hz */
       }
   }
   ```
2. Declare it in `rover/App/Inc/app_tasks.h`.
3. Create it in `App_Tasks_Create()`: `xTaskCreate(My_Task, "MyTask", 512, NULL, 2, NULL);`
4. If it shares data with another task, protect it with a mutex (like `IMUMutex`) or keep it a single
   `volatile` variable written by one task only.
5. Check the heap: all task stacks come from the 60 000 B FreeRTOS heap together with micro-ROS. Watch the
   free heap with `xPortGetFreeHeapSize()` in Live Expressions.
