/**
 * @file    microros.h
 * @brief   micro-ROS Transport, Node Initialization, and Telemetry Task Header.
 * @author  Khaled ElSisy / Jessica Jacob
 */

#ifndef ROVER_APP_INC_MICROROS_H_
#define ROVER_APP_INC_MICROROS_H_

#ifdef __cplusplus
extern "C" {
#endif

#include "usart.h"
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#include <rcl/rcl.h>
#include <rcl/error_handling.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <uxr/client/transport.h>
#include <rmw_microxrcedds_c/config.h>
#include <rmw_microros/rmw_microros.h>

#include <sensor_msgs/msg/imu.h>
#include <std_msgs/msg/float32_multi_array.h>
#include <std_msgs/msg/float64_multi_array.h>
#include <std_msgs/msg/int32.h>
#include <std_msgs/msg/int32_multi_array.h>

/* Hardware Peripheral Binding */
#define MICROROS_UART                   &huart2

/* ============================================================================
 * Micro-ROS Builtin Transport Callbacks
 * ============================================================================ */

bool cubemx_transport_open(struct uxrCustomTransport *transport);
bool cubemx_transport_close(struct uxrCustomTransport *transport);
size_t cubemx_transport_write(struct uxrCustomTransport *transport, const uint8_t *buf, size_t len, uint8_t *err);
size_t cubemx_transport_read(struct uxrCustomTransport *transport, uint8_t *buf, size_t len, int timeout, uint8_t *err);

void *microros_allocate(size_t size, void *state);
void microros_deallocate(void *pointer, void *state);
void *microros_reallocate(void *pointer, size_t size, void *state);
void *microros_zero_allocate(size_t number_of_elements, size_t size_of_element, void *state);

/* ============================================================================
 * Public Application Prototypes
 * ============================================================================ */

/**
 * @brief Spawns the main micro-ROS communication thread.
 */
void App_microROS_Task_Create(void);

/**
 * @brief Main micro-ROS task entry point.
 */
void microros_task(void *argument);

/**
 * @brief Secondary task entry point for encoder publishing.
 */
void EncoderPublishTask(void *argument);

/**
 * @brief Creates micro-ROS node, publishers, subscribers, and executor.
 * @return true on success, false on failure.
 */
bool microros_create_entities(void);

/**
 * @brief Safely tears down all micro-ROS entities and resets velocity targets.
 */
void microros_destroy_entities(void);

/**
 * @brief Subscriber callback for wheel velocity setpoints [/Wheel_RadPerSec].
 */
void Wheel_Velocity_callback(const void *msgin);

void LED_Status_Task(void* argument);

void Telemetry_Task(void* argument);

void drill_motorsCmd_callback(const void * msgin);

#ifdef __cplusplus
}
#endif

#endif /* ROVER_APP_INC_MICROROS_H_ */
