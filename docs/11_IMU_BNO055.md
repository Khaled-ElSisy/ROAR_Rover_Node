# 11 — IMU (BNO055)

The **Bosch BNO055** combines an accelerometer, a gyroscope and a magnetometer with an on-chip processor that
does the **sensor fusion** itself. The firmware reads orientation that is already fused, so the STM32 needs no
fusion maths.

Files: `rover/ECAL/Src/Adafruit_BNO055.c` / `.h` (an STM32 HAL port of Adafruit's BNO055 library) and
`IMU_Task()` in `rover/App/Src/app_tasks.c`.

## 1. Connection

| Item | Value |
|---|---|
| Bus | I2C1, 100 kHz (PB8 = SCL, PB9 = SDA) |
| Address | **0x28** (ADR pin low). The driver uses the 8-bit form `BNO055_ADDRESS_A = 0x50`; 0x29 → `BNO055_ADDRESS_B = 0x52` |
| Mode | `OPERATION_MODE_NDOF` (9-axis fusion, absolute orientation) |

## 2. Start-up (`Adafruit_BNO055_Begin()`)

`IMU_Task` calls:

```c
Adafruit_BNO055_Init(&hi2c1, 55, BNO055_ADDRESS_A);   /* store the I2C handle, sensor id, address */
Adafruit_BNO055_Begin(OPERATION_MODE_NDOF);
```

`Begin()`:

1. writes `0x20` to `SYS_TRIGGER`: a **software reset**, then waits 650 ms;
2. reads `CHIP_ID` and checks it is `0xA0`. If the I2C write or this check fails, `Begin()` returns early and the sensor stays unconfigured;
3. sets normal power mode;
4. sets the operating mode (NDOF).

## 3. Reading (every 100 ms)

| Call | Register block | Conversion | Result |
|---|---|---|---|
| `Adafruit_BNO055_GetQuat(&q)` | quaternion, 8 bytes | raw / 2¹⁴ | unit quaternion w, x, y, z |
| `Adafruit_BNO055_GetVector(VECTOR_GYROSCOPE, gyro)` | gyro, 6 bytes | raw / 16 | **deg/s** |
| `Adafruit_BNO055_GetVector(VECTOR_LINEARACCEL, lin_acc)` | linear acceleration, 6 bytes | raw / 100 | **m/s²**, gravity removed |

The values are copied into `g_bno055_data` under `IMUMutex`.

## 4. From BNO055 data to `sensor_msgs/Imu`

`microros_publish_imu_telemetry()` (`microros.c`):

| `sensor_msgs/Imu` field | Value |
|---|---|
| `orientation.w/x/y/z` | quaternion as read |
| `angular_velocity.x/y/z` | gyro × π/180 (deg/s → **rad/s**, the ROS standard) |
| `linear_acceleration.x/y/z` | linear acceleration in m/s² |
| `header.frame_id` | `imu_link` |
| covariance fields | left at 0 |

> `linear_acceleration` is the BNO055's **linear** acceleration, with gravity already removed. Many ROS
> packages (e.g. `robot_localization`) expect **total** acceleration including gravity, read with
> `VECTOR_ACCELEROMETER`. Check what the high-level node expects before you fuse this data.

## 5. Calibration

The BNO055 calibrates itself continuously in NDOF mode. `Adafruit_BNO055_GetCalibration(&sys, &gyro, &accel, &mag)`
returns a status of **0 (uncalibrated) … 3 (fully calibrated)** for each sensor. To get good values after power-up:

- **Gyro:** keep the rover still for a few seconds.
- **Magnetometer:** rotate the rover (or the IMU) slowly through a few orientations / figure-eights.
- **Accelerometer:** place it in several orientations (hardest to do on a rover; usually done on the bench).

Calibration is lost at power-off: the current code does not save or restore the calibration offsets.
Mount the IMU **away from motors and power cables**, because their magnetic fields disturb the magnetometer and
therefore the heading.

## 6. Axes

The axes follow the chip's default mounting (P1 in the BNO055 datasheet). If the board is mounted rotated
on the rover, the orientation will be rotated too. Either fix the mounting, set the BNO055 axis-remap
registers, or account for it in the TF tree (`imu_link` → `base_link`) on the high level.
