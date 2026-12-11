# 05 — How the Project Was Built (step by step)

This chapter rebuilds the rover node **from an empty CubeMX project** to the firmware in this repo. You do
not have to repeat it to use the firmware. Read it to understand **why** every part exists, or follow it when
you create a similar node.

```mermaid
flowchart LR
    A[1 New CubeMX project] --> B[2 Clock]
    B --> C[3 Peripherals]
    C --> D[4 FreeRTOS]
    D --> E[5 micro-ROS settings]
    E --> F[6 Generate Makefile project]
    F --> G[7 Add micro-ROS utils]
    G --> H[8 Edit the Makefile]
    H --> I[9 Add the rover/ layers]
    I --> J[10 Start the app in main.c]
    J --> K[11 Build, flash, connect]
```

---

## 1. New CubeMX project

1. STM32CubeMX → **Access to MCU Selector** → `STM32F412RETx` → Start Project.
2. **System Core › SYS › Timebase Source = TIM1.** FreeRTOS uses SysTick, so the HAL needs another timer
   for `HAL_GetTick()`. CubeMX warns about this if you forget.
3. Do not assign PA13/PA14 to anything else: they are the ST-Link's SWD pins. (The rover `.ioc` leaves
   *SYS › Debug* at its default, which keeps SWD active after reset. Setting it to **Serial Wire** reserves the
   pins explicitly and is recommended for new projects.)

## 2. Clock

*Clock Configuration* tab:

- Input: **HSI** (internal 16 MHz). PLL source = HSI, M = 8, N = 100, P = 2 → **SYSCLK = 100 MHz**.
- AHB /1 (HCLK 100 MHz), APB1 /2 (50 MHz), APB2 /1 (100 MHz).

All timers then count at 100 MHz. See [04 §2](04_Hardware_and_Pinout.md#2-clock-tree).

## 3. Peripherals

Configure each one in *Pinout & Configuration*. The reason for each choice is in the last column.

| Peripheral | Settings | Why |
|---|---|---|
| **USART2** | Asynchronous, 115200 8N1; DMA RX **circular** + DMA TX normal; USART2 global interrupt on | micro-ROS link. The DMA transport needs circular RX so no byte is lost. |
| **TIM2** | Combined Channels = *Encoder Mode*, PSC 0, ARR max (32-bit) | Right wheel encoder; 32 bits never wraps in practice |
| **TIM3** | *Encoder Mode*, PSC 0, ARR 65535 | Left wheel encoder |
| **TIM4** | *Encoder Mode*, PSC 0, ARR 65535 | Drill encoder |
| **TIM14** | CH1 PWM Generation, PSC 5, ARR 1023 | Right wheel PWM, 16.28 kHz |
| **TIM8** | CH1 PWM Generation, PSC 5, ARR 1023 | Left wheel PWM, 16.28 kHz |
| **TIM5** | CH1 + CH2 PWM Generation, PSC 5, ARR 1023 | Drill and auger PWM |
| **TIM12** | CH1 PWM Generation, PSC 199, ARR 9999 | Servo, 50 Hz |
| **TIM6** | Activated, PSC 99, ARR 65535 | 1 µs counter for the HX711 bit-bang timing |
| **ADC1** | IN4, 12-bit, single conversion, ADC interrupt on | ACS712 current sensor |
| **I2C1** | I2C, 100 kHz, PB8/PB9 | BNO055 IMU |
| **USART1** | Asynchronous 115200, DMA RX/TX | Reserved for a RoboClaw, unused today |
| **GPIO** | Outputs PA6, PB15 (wheel DIR), PC2, PC3 (drill DIR), PB2 (LED), PC8 (HX711 SCK); inputs PC9 (HX711 DT), PC13 (tare button, pull-down) | |
| **NVIC** | All peripheral interrupts at **priority 5** | ≥ 5 so FreeRTOS `FromISR` functions are allowed |

Give the pins **user labels** (right-click › Enter User Label). CubeMX turns them into macros in `main.h`,
e.g. `Right_Wheel_Dir_Pin`, `Right_Wheel_Dir_GPIO_Port`, which the drivers use instead of raw pin numbers.

## 4. FreeRTOS

*Middleware › FREERTOS*:

- Interface: **CMSIS_V2**.
- Config parameters: `TOTAL_HEAP_SIZE` = **60000**. micro-ROS allocates its memory from this heap.
- Leave the default task (`defaultTask`). Our own tasks are created in code, not in CubeMX.

## 5. micro-ROS-specific settings

These are the settings the official micro-ROS for STM32CubeMX guide requires:

- USART2 DMA: RX **circular**, TX normal, both **byte** width.
- USART2 global interrupt **enabled**.
- FreeRTOS heap large enough (60 000 B here).
- The task that runs micro-ROS needs a large stack. Ours is created in code with **3072 words (12 KB)**.

## 6. Generate a Makefile project

*Project Manager*:

- Project name `f412_microros`, location of your choice.
- **Toolchain / IDE = Makefile.** The micro-ROS library builder reads the compiler flags from the Makefile.
- *Code Generator*: **Generate peripheral initialization as a pair of .c/.h files per peripheral**.

Press **GENERATE CODE**. You get `Core/`, `Drivers/`, `Middlewares/`, the `Makefile`, the linker script and the
startup file.

## 7. Add the micro-ROS utils

In the project folder:

```bash
git clone -b humble https://github.com/micro-ROS/micro_ros_stm32cubemx_utils.git
```

Then generate the static library once with Docker (see [07 §5](07_microROS_Integration.md#5-regenerating-the-micro-ros-library)).
It reads the CFLAGS from the Makefile and creates
`micro_ros_stm32cubemx_utils/microros_static_library/libmicroros/` (library + headers).

> In this repo, the library is **already built and committed**, so you do not need Docker to build.

## 8. Edit the Makefile

Add the micro-ROS block below `all:` (this is exactly what the repo's `Makefile` contains):

```makefile
#######################################
# micro-ROS addons
#######################################
LDFLAGS += micro_ros_stm32cubemx_utils/microros_static_library/libmicroros/libmicroros.a
C_INCLUDES += -Imicro_ros_stm32cubemx_utils/microros_static_library/libmicroros/microros_include
# Add micro-ROS utils
C_SOURCES += micro_ros_stm32cubemx_utils/extra_sources/custom_memory_manager.c
C_SOURCES += micro_ros_stm32cubemx_utils/extra_sources/microros_allocators.c
C_SOURCES += micro_ros_stm32cubemx_utils/extra_sources/microros_time.c
# Set here the custom transport implementation
C_SOURCES += micro_ros_stm32cubemx_utils/extra_sources/microros_transports/dma_transport.c
print_cflags:
	@echo $(CFLAGS)
```

| Line | Why |
|---|---|
| `libmicroros.a` | the micro-ROS library itself |
| `microros_include` | its headers (`rcl/`, `rclc/`, `std_msgs/`…) |
| `custom_memory_manager.c`, `microros_allocators.c` | let micro-ROS allocate memory from the FreeRTOS heap |
| `microros_time.c` | `clock_gettime()` for micro-ROS, based on the FreeRTOS tick |
| `dma_transport.c` | send/receive XRCE-DDS bytes over a UART with DMA |
| `print_cflags` | lets the Docker library builder read the exact compiler flags |

Then add our own code:

```makefile
#	Header Files
C_INCLUDES += -Irover/App/Inc
C_INCLUDES += -Irover/ECAL/Inc
C_SOURCES += rover/App/Src/app_main.c \
rover/App/Src/app_tasks.c \
rover/App/Src/microros.c \
rover/ECAL/Src/Adafruit_BNO055.c \
rover/ECAL/Src/VelocityController.c \
rover/ECAL/Src/Wheels.c \
rover/ECAL/Src/hx711.c \
rover/ECAL/Src/Drill.c \
rover/ECAL/Src/current_sensor.c \
rover/ECAL/Src/Servo.c
```

> ⚠️ CubeMX **regenerates the whole Makefile** on every GENERATE CODE, and these blocks are lost. After each
> regeneration, check that both blocks are still there (see [14 §3](14_Contributing.md#3-regenerating-code-with-cubemx)).

## 9. Add the `rover/` layers

Create the folders and write the drivers bottom-up (details in the later chapters):

```
rover/
├── ECAL/                       ← one driver per external component
│   ├── Inc/ Src/
│   ├── Wheels.*                ← motor PWM + DIR, encoder accumulation       → 09
│   ├── VelocityController.*    ← PID speed loop (+ VelocityController_Config.h) → 09
│   ├── Drill.*                 ← drill/auger PWM + DIR, drill encoder start  → 10
│   ├── Servo.*                 ← servo angle → pulse                          → 10
│   ├── current_sensor.*        ← ACS712 offset calibration                    → 10
│   ├── hx711.*                 ← load-cell bit-bang driver                    → 10
│   └── Adafruit_BNO055.*       ← IMU driver (port of Adafruit's library)      → 11
└── App/                        ← what the node does
    ├── app_main.*              ← App_Main_Init(): creates all tasks
    ├── app_tasks.*             ← IMU, wheel, drill tasks                      → 06
    └── microros.*              ← micro-ROS node, topics, state machine        → 07, 08
```

Order that works well: test each driver alone first (for example, spin one wheel with `Motor_setPWM()` from a
test task), then add the PID, then micro-ROS last.

## 10. Start the application from `main.c`

In `Core/Src/main.c`, inside the USER CODE blocks so CubeMX keeps them:

```c
/* USER CODE BEGIN Includes */
#include "app_main.h"
#include "Drill.h"
/* USER CODE END Includes */
...
  MX_TIM12_Init();              /* last generated init call */
  /* USER CODE BEGIN 2 */
  App_Main_Init();              /* creates the micro-ROS, LED, IMU, wheel and drill tasks */
  /* USER CODE END 2 */

  osKernelInitialize();
  MX_FREERTOS_Init();           /* creates the CubeMX defaultTask */
  osKernelStart();              /* never returns */
```

`App_Main_Init()` (`rover/App/Src/app_main.c`) calls `App_microROS_Task_Create()` and `App_Tasks_Create()`.
The tasks start running when `osKernelStart()` starts the scheduler.

## 11. Build, flash, connect

Follow [03 Environment Setup §9–§12](03_Environment_Setup.md#9-build): build, flash with the ST-Link, start
the agent, and check that `/stm32_Rover_node` appears in `ros2 node list`.
