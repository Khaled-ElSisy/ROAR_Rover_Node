# 07 — micro-ROS Integration

## 1. The pieces

```mermaid
flowchart LR
    subgraph MCU["STM32 (firmware/rover_node)"]
        APP["microros.c<br/>node, publishers,<br/>subscribers, executor"]
        LIB["libmicroros.a<br/>(rcl, rclc, XRCE-DDS client)"]
        TR["dma_transport.c<br/>UART2 + DMA"]
        AL["microros_allocators.c<br/>FreeRTOS heap"]
        APP --> LIB --> TR
        LIB --> AL
    end
    TR <-- "USART2 115200" --> AG["micro-ROS Agent (PC)"]
    AG <--> ROS["ROS 2 Humble network"]
```

| Piece | File | Job |
|---|---|---|
| Our micro-ROS code | `rover/App/Src/microros.c` | Creates the node, topics and executor; runs the connection state machine; publishes telemetry |
| micro-ROS library | `micro_ros_stm32cubemx_utils/microros_static_library/libmicroros/` | ROS 2 client (rcl, rclc) + XRCE-DDS client, prebuilt for Cortex-M4F |
| Transport | `micro_ros_stm32cubemx_utils/extra_sources/microros_transports/dma_transport.c` | Sends and receives the bytes over a UART with DMA |
| Allocators | `extra_sources/microros_allocators.c`, `custom_memory_manager.c` | micro-ROS memory comes from the FreeRTOS heap |
| Time | `extra_sources/microros_time.c` | `clock_gettime()` from the FreeRTOS tick |

## 2. Required CubeMX settings

All of these are already in `f412_microros.ioc`. If you rebuild the project, set them again (see
[05](05_How_the_Project_Was_Built.md)):

- **USART2**: asynchronous 115200 8N1, global interrupt enabled.
- **USART2 DMA**: RX on DMA1 Stream5, **circular**, byte; TX on DMA1 Stream6, normal, byte.
- **FreeRTOS** heap 60 000 B; the micro-ROS task stack is 3072 words.
- **Toolchain = Makefile** (needed by the library builder).

## 3. How our code plugs into micro-ROS

`microros.h` selects the UART:

```c
#define MICROROS_UART   &huart2
```

`microros_task()` (`microros.c`) starts with two set-up calls:

1. `microros_setup_transport()` → `rmw_uros_set_custom_transport(true, MICROROS_UART, cubemx_transport_open, …close, …write, …read)`:
   micro-ROS will call these four functions from `dma_transport.c` to move bytes.
2. `microros_setup_allocator()` → replaces the default allocator with `microros_allocate / deallocate / reallocate / zero_allocate`,
   so every micro-ROS allocation uses the FreeRTOS heap.

### The DMA transport in short

- `cubemx_transport_open()` starts `HAL_UART_Receive_DMA()` into a **2048-byte circular buffer**. From then on the DMA writes every received byte into the buffer by itself.
- `cubemx_transport_read()` looks at the DMA counter to see how far the DMA has written, and copies the new bytes out.
- `cubemx_transport_write()` sends with `HAL_UART_Transmit_DMA()` and waits until it finishes.

## 4. Library configuration (`colcon.meta`)

The static library has hard limits that are fixed at **build time**, in
`micro_ros_stm32cubemx_utils/microros_static_library/library_generation/colcon.meta`:

| Option | Value | Rover node usage |
|---|---|---|
| `RMW_UXRCE_MAX_NODES` | 1 | 1 (`stm32_Rover_node`) |
| `RMW_UXRCE_MAX_PUBLISHERS` | 10 | **4** |
| `RMW_UXRCE_MAX_SUBSCRIPTIONS` | 5 | **2** |
| `RMW_UXRCE_MAX_SERVICES` | 1 | 0 |
| `RMW_UXRCE_MAX_CLIENTS` | 1 | 0 |
| `RMW_UXRCE_MAX_HISTORY` | 4 | |

If you need more than 10 publishers or 5 subscriptions, raise the number here **and regenerate the library**
(§5). Otherwise `rclc_publisher_init_*` fails, `microros_create_entities()` returns false, and the node never
connects.

There is also a limit **in our code**: the executor is created with `MICROROS_EXECUTOR_HANDLES 2U`
(`microros.c`), one handle per subscription. Adding a third subscription means raising this to 3.

## 5. Regenerating the micro-ROS library

Regenerate when you change `colcon.meta`, add message packages, change CPU/FPU compiler flags, or when
`libmicroros/` is missing.

```bash
# WSL / Linux, from the repo root, Docker running
bash scripts/build_microros_lib.sh
```

The script:

1. Converts the Makefile to LF line endings (`dos2unix`).
2. Backs up the existing `libmicroros/`.
3. Runs, from `firmware/rover_node`:
   ```bash
   docker run -it --rm -v $(pwd):/project \
     --env MICROROS_LIBRARY_FOLDER=micro_ros_stm32cubemx_utils/microros_static_library \
     microros/micro_ros_static_library_builder:humble
   ```

Inside the container, the builder:

- runs `make print_cflags` and asks **"Do you want to continue with them? (y/n)"**. Check that the flags contain `-mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard`, then press **y**;
- cross-compiles the ROS 2 Humble client packages (5–15 minutes);
- replaces `libmicroros/` with the new `libmicroros.a` and `microros_include/`.

Afterwards do **Project → Clean** and rebuild in CubeIDE.

> The warning `'rcutils' exports library 'dl' which couldn't be found` is **normal**.
> If your internet drops during the build, just run the script again.

## 6. The connection state machine

`microros_task()` never assumes the agent is there. It runs this state machine forever:

```mermaid
stateDiagram-v2
    [*] --> WAITING_AGENT
    WAITING_AGENT --> WAITING_AGENT: ping fails → wait 100 ms
    WAITING_AGENT --> CREATE_ENTITIES: ping OK
    CREATE_ENTITIES --> AGENT_CONNECTED: node + topics created
    CREATE_ENTITIES --> DESTROY_ENTITIES: creation failed
    AGENT_CONNECTED --> AGENT_CONNECTED: every 100 ms: spin, watchdog, publish
    AGENT_CONNECTED --> DESTROY_ENTITIES: ping every 2 s fails
    DESTROY_ENTITIES --> WAITING_AGENT: everything freed, wheel targets = 0
```

| State | What happens | Status LED (PB2) |
|---|---|---|
| `MICROROS_WAITING_AGENT` | `rmw_uros_ping_agent(50 ms, 1 try)`; if no answer, wait 100 ms and try again | toggles every **100 ms** (fast) |
| `MICROROS_CREATE_ENTITIES` | `microros_create_entities()`: node, 4 publishers, 2 subscriptions, executor | toggles every 100 ms |
| `MICROROS_AGENT_CONNECTED` | every 100 ms: `rclc_executor_spin_some()` (1 ms), command watchdog, publish 3 topics; every 20 loops (2 s) ping the agent | toggles every **500 ms** (slow) |
| `MICROROS_DESTROY_ENTITIES` | `microros_destroy_entities()`: wheel targets set to 0, all entities freed | toggles every 1500 ms (only briefly) |

Why this matters: you can start the agent **before or after** the board, unplug the USB cable, or restart the
agent. The board reconnects by itself, and the wheels stop while the link is down.

### The command watchdog

`microros_apply_command_watchdog()` runs on every connected loop. If the last `/Wheel_RadPerSec` message is
older than **500 ms** (`WHEEL_CMD_TIMEOUT_MS`), both wheel targets are set to 0. So a high-level program must
**keep publishing** wheel commands (e.g. at 10–20 Hz); a single message moves the rover for only half a second.

## 7. How to add a publisher

Example: publish the drill height as `std_msgs/Float32` on `/drilling/height`.

1. Include the message type in `rover/App/Inc/microros.h`:
   ```c
   #include <std_msgs/msg/float32.h>
   ```
2. In `microros.c`, add a publisher and a message:
   ```c
   static rcl_publisher_t height_publisher;
   static std_msgs__msg__Float32 height_msg;
   ```
3. In `microros_create_entities()`, after the other publishers:
   ```c
   if (rclc_publisher_init_default(&height_publisher, &node,
           ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "/drilling/height") != RCL_RET_OK) return false;
   ```
4. In `microros_destroy_entities()`: `rcl_publisher_fini(&height_publisher, &node);`
5. In the `MICROROS_AGENT_CONNECTED` case, after the other publishes:
   ```c
   height_msg.data = drill_current_height;
   rcl_publish(&height_publisher, &height_msg, NULL);
   ```
6. Build, flash, and check with `ros2 topic echo /drilling/height`.

Use `rclc_publisher_init_best_effort()` instead of `_default` (reliable) for fast data where a lost message
does not matter.

## 8. How to add a subscriber

1. Declare the subscription and its message in `microros.c`. For array messages, also give the message a
   **static buffer**, as done for `/drilling/motors_cmd`:
   ```c
   static rcl_subscription_t my_sub;
   static std_msgs__msg__Int32MultiArray my_msg;
   static int32_t my_buffer[4];
   ```
2. Write the callback. Keep it short; it runs inside the micro-ROS task:
   ```c
   static void my_callback(const void *msgin)
   {
       const std_msgs__msg__Int32MultiArray *m = (const std_msgs__msg__Int32MultiArray *)msgin;
       if (m->data.size < 4) return;          /* always check the length */
       /* store values in variables; let a task act on them */
   }
   ```
3. In `microros_create_entities()`:
   ```c
   my_msg.data.data = my_buffer; my_msg.data.size = 0; my_msg.data.capacity = 4;
   if (rclc_subscription_init_default(&my_sub, &node,
           ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32MultiArray), "/my_topic") != RCL_RET_OK) return false;
   if (rclc_executor_add_subscription(&executor, &my_sub, &my_msg, &my_callback, ON_NEW_DATA) != RCL_RET_OK) return false;
   ```
4. Raise `MICROROS_EXECUTOR_HANDLES` by one, and add `rcl_subscription_fini(&my_sub, &node);` to `microros_destroy_entities()`.

## 9. QoS notes

| Topic | QoS | Why |
|---|---|---|
| `/Wheel_RadPerSec` | **best-effort** | sent often; an old command is useless, so do not re-send |
| `/drilling/motors_cmd` | **best-effort** | same |
| all publishers | reliable (`_default`) | |

A publisher on the PC side must use a **compatible** QoS. A reliable publisher can talk to a best-effort
subscriber, so `ros2 topic pub` (reliable by default) works with both command topics.
