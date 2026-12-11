/**
 * @file    app_tasks.h
 * @brief   Application Layer FreeRTOS Task Definitions & Global Interfaces.
 * @author  Jessica Jacob
 * @date    2026-08-03
 *
 * @note    HANDOFF NOTE FOR FUTURE TEAMS:
 *          1. Shared global structures (like g_bno055_data) MUST be protected using
 *             their associated mutexes (e.g., IMUMutex) during read and write operations.
 *          2. Velocity commands (g_left_velocity_cmd, g_right_velocity_cmd) are updated
 *             via micro-ROS callbacks and consumed by App_Wheel_SetVelocity_Task.
 */

#ifndef ROVER_APP_INC_APP_TASKS_H_
#define ROVER_APP_INC_APP_TASKS_H_

#ifdef __cplusplus
extern "C" {
#endif

#include "FreeRTOS.h"
#include "queue.h"
#include "semphr.h"
#include "task.h"

#include "Adafruit_BNO055.h"
#include <stdint.h>

/* ============================================================================
 * Type Definitions
 * ============================================================================ */

/**
 * @brief Telemetry container for IMU measurements.
 */
typedef struct
{
    Quaternion quat;
    double gyro[3];     /**< [X, Y, Z] in deg/s */
    double lin_acc[3];  /**< [X, Y, Z] in m/s^2 */
} BNO055_Data_t;


/* ============================================================================
 * Shared Global Variables & Synchronization Primitives
 * ============================================================================ */

extern SemaphoreHandle_t IMUMutex;
extern BNO055_Data_t g_bno055_data;

/* ============================================================================
 * Public Function Prototypes
 * ============================================================================ */

/**
 * @brief  Creates and spawns all application-layer FreeRTOS tasks and mutexes.
 */
void App_Tasks_Create(void);

/* Task Entry Points */
void IMU_Task(void *argument);
void Drill_LoadCell_Task(void *argument);
void Wheel_SetVelocity(void *argument);
void Drill_Sensors_Task(void *argument);

#ifdef __cplusplus
}
#endif

#endif /* ROVER_APP_INC_APP_TASKS_H_ */
