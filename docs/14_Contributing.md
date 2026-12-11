# 14 — Contributing

## 1. Code organisation rules

- **Our code lives in `firmware/rover_node/rover/`.** CubeMX never touches this folder.
- **ECAL** (`rover/ECAL`): one driver per external component. A driver may use HAL handles and macros from
  `Core/`, but knows nothing about ROS or tasks.
- **App** (`rover/App`): tasks, micro-ROS, timing. Tasks call ECAL functions; they do not write registers.
- **Configuration in headers.** Constants that someone may need to change (gains, limits, pins of a driver)
  go in a header, as in `VelocityController_Config.h`, `Drill.h`, `Servo.h`, `current_sensor.h`.
- **Shared data**: written by one task only. If more than one value must be read together, protect it with a
  mutex (like `IMUMutex`).
- **Callbacks stay short.** micro-ROS subscription callbacks store values; tasks act on them.

## 2. Naming conventions (as used in the code)

| What | Style | Examples |
|---|---|---|
| App functions | `App_…` | `App_Main_Init()`, `App_Tasks_Create()` |
| Driver functions | `<Driver>_…` | `Motor_setPWM()`, `VC_Update()`, `Drill_Init()`, `Servo_SetAngle()`, `HX711_Tare()` |
| Driver types | `…_t` / `…_HandleTypeDef` | `Motor_t`, `VelocityController_t`, `HX711_t`, `Servo_HandleTypeDef` |
| Config constants | `UPPER_CASE` with driver prefix | `VC_KP`, `DRILL_ENCODER_PPR`, `SERVO_MAX_PULSE_US` |
| Shared globals | `g_…` | `g_left_velocity_cmd`, `g_bno055_data` |
| Pin names | CubeMX user labels | `Right_Wheel_Dir_Pin`, `Drill_DIR_GPIO_Port` |

## 3. Regenerating code with CubeMX

When you change pins/peripherals in `f412_microros.ioc` and press **GENERATE CODE**:

- ✅ Kept: `rover/`, `micro_ros_stm32cubemx_utils/`, and anything inside `/* USER CODE BEGIN … */ … /* USER CODE END … */`.
- ❌ Overwritten: everything else in `Core/`, and the **Makefile**.

After every regeneration:

1. **Makefile:** check that the *micro-ROS addons* block and the `rover/` include/source lines are still
   there ([05 §8](05_How_the_Project_Was_Built.md#8-edit-the-makefile)). Diff it with git and re-add what is missing.
2. **`main.c`:** check that `#include "app_main.h"` and the `App_Main_Init();` call are still inside their `USER CODE` blocks.
3. Check that **USART2 DMA** (circular RX) and the **USART2 global interrupt** are still enabled.
4. Build, flash, and run the agent test ([12 §2](12_Bringup_and_Testing.md#2-agent-link)).
5. Update [04 Hardware & Pinout](04_Hardware_and_Pinout.md).

Use the same CubeMX version (6.16.1 or newer, agreed by the team) and FW_F4 package (1.28.3) across the team.
If someone upgrades, the whole team upgrades, in one dedicated commit.

## 4. micro-ROS library

- The prebuilt library in `micro_ros_stm32cubemx_utils/microros_static_library/libmicroros/` is committed on
  purpose, so everyone can build without Docker.
- Keep `micro_ros_stm32cubemx_utils` on the **humble** branch, matching the agent and the high-level computer.
- Only regenerate it (with `scripts/build_microros_lib.sh`) for a real reason: more entities, new message
  types, or changed CPU/FPU flags. Commit the new library in its own commit and say why.

## 5. Git workflow

- `main` always builds and has been tested on hardware.
- Work on a branch per feature or fix: `feature/<short-name>`, `fix/<short-name>`.
- Commit messages: imperative, with a layer prefix when useful: `ECAL: add INA219 driver`,
  `App: publish drill height`, `Docs: add servo calibration`.
- Open a pull request and get one teammate's review. In the PR description, note **how you tested it on hardware**.
- Never commit `build/`, `Debug/`, `.metadata/` or personal IDE settings (see `.gitignore`).
- Keep the docs in the same PR as the code change: new topic → [08](08_ROS_Interface.md), new pin →
  [04](04_Hardware_and_Pinout.md), new task → [06](06_Firmware_Architecture.md), new driver → the matching
  subsystem chapter.

## 6. Before you open a pull request

- [ ] Builds with no new warnings.
- [ ] Flashed and tested on the real board (describe the test in the PR).
- [ ] Agent connects; all topics in [08](08_ROS_Interface.md) still appear at their rates.
- [ ] Stack/heap still have margin (FreeRTOS view, `xPortGetFreeHeapSize()`).
- [ ] Docs updated.

## 7. Repository ownership

This repository is meant to move between team accounts over the seasons. Keep it **account-independent**:
no personal paths, user names or tokens in code, docs or scripts, and use relative links. After a transfer,
GitHub redirects the old URL, but update your remotes anyway:

```bash
git remote set-url origin <new-repo-url>
```
