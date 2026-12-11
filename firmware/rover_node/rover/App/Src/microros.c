#include "microros.h"
#include "app_tasks.h"
#include "Wheels.h"
#include "VelocityController_Config.h"
#include "FreeRTOS.h"
#include "task.h"
#include "gpio.h"
#include "main.h"
#include "VelocityController.h"
#include "Drill.h"
#include "current_sensor.h"
#include <micro_ros_utilities/string_utilities.h>
#include <micro_ros_utilities/type_utilities.h>
#include <stdio.h>
#include "Servo.h"

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

#define WHEEL_CMD_TIMEOUT_MS     500U
#define AGENT_PING_EVERY_N_LOOPS 20U /* Ping every 2 seconds (20 * 100ms) */

volatile float g_right_velocity_cmd = 0.0f;
volatile float g_left_velocity_cmd  = 0.0f;
volatile uint8_t microros_ready     = 0;
volatile TickType_t g_last_cmd_time = 0;

extern BNO055_Data_t g_bno055_data;
extern VelocityController_t left_controller;
extern VelocityController_t right_controller;

extern Servo_HandleTypeDef drill_servo;

static rclc_support_t support;
static rcl_allocator_t allocator;
static rcl_node_t node;
static rclc_executor_t executor;

#define MICROROS_EXECUTOR_HANDLES 2U

static rcl_publisher_t encoder_publisher;
static rcl_publisher_t imu_publisher;
static rcl_publisher_t loadcell_publisher;
static rcl_subscription_t WheelSub;

static std_msgs__msg__Float64MultiArray EncoderMsg;
static std_msgs__msg__Float32MultiArray WheelSpeedMsg;
static sensor_msgs__msg__Imu imu_msg;

typedef enum {
	MICROROS_WAITING_AGENT,
	MICROROS_CREATE_ENTITIES,
	MICROROS_AGENT_CONNECTED,
	MICROROS_DESTROY_ENTITIES
} microros_state_t;

microros_state_t microros_state = MICROROS_WAITING_AGENT;

extern float drill_auger_current;
extern int16_t drill_position;
extern float drill_current_weight;
extern CurrentSensor_t drill_current_sensor;

typedef struct {

	rcl_subscription_t 					drill_motorsCmd_subscriber;
	std_msgs__msg__Int32MultiArray 		drill_motorsCmd_msg;
	int32_t 							drill_motorsCmd_buffer[3];

	rcl_publisher_t 					drill_sensor_feedback_publisher;
	std_msgs__msg__Float32MultiArray	drill_sensor_feedback_msg;
	float								drill_sensor_feedback_buffer[4];

} MicroROS_Drill;

MicroROS_Drill microros_drill;
TaskHandle_t microros_task_h = NULL;
TaskHandle_t telemetry_task_h = NULL;
TaskHandle_t led_status_task_h = NULL;

double left_rev = 0.0, right_rev = 0.0;
double right_pos = 0.0, left_pos = 0.0;
double timestamp_sec = 0;
uint16_t servo_msg =0;

static void microros_setup_transport(void);
static void microros_setup_allocator(void);
static void microros_apply_command_watchdog(void);
static void microros_publish_encoder_telemetry(int64_t time_ns);
static void microros_publish_imu_telemetry(int64_t time_ns);
static void microros_publish_drill_telemetry(void);

void App_microROS_Task_Create(void)
{
	/* Micro-ROS Task assigned Priority 3 */
	if (xTaskCreate(microros_task, "microROS_Task", 3072, NULL, 3, &microros_task_h) == pdFAIL)
	{
		while(1);
	}

	if (xTaskCreate(LED_Status_Task, "LED_status", 256, NULL, 3, &led_status_task_h) == pdFAIL)
	{
		while(1);
	}
}

void LED_Status_Task(void* argument)
{
	uint16_t delay = 100;
	for (;;)
	{
		switch (microros_state)
		{
		case MICROROS_WAITING_AGENT: delay = 100; break;
		case MICROROS_CREATE_ENTITIES: delay = 100; break;
		case MICROROS_AGENT_CONNECTED: delay = 500; break;
		case MICROROS_DESTROY_ENTITIES: delay = 1500; break;
		}

		HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_2);
		vTaskDelay(delay);
	}
}

void Wheel_Velocity_callback(const void * msgin)
{
	const std_msgs__msg__Float32MultiArray * msg = (const std_msgs__msg__Float32MultiArray *)msgin;
	if (msg->data.size >= 2)
	{
		g_right_velocity_cmd = msg->data.data[0];
		g_left_velocity_cmd  = msg->data.data[1];
		g_last_cmd_time = xTaskGetTickCount();
	}
}

void drill_motorsCmd_callback(const void * msgin)
{
	const std_msgs__msg__Int32MultiArray* msg = (const std_msgs__msg__Int32MultiArray*)msgin;

	Drill_setAugerDutyCycle(msg->data.data[0]);
	Drill_setDrillDutyCycle(msg->data.data[1]);
//	Servo_SetAngle(&drill_servo, msg->data.data[2]);
	Servo_SetAngle(&drill_servo, msg->data.data[2]);
	servo_msg = msg->data.data[2];
}

bool microros_create_entities(void)
{
	allocator = rcl_get_default_allocator();

	if (rclc_support_init(&support, 0, NULL, &allocator) != RCL_RET_OK) return false;
	if (rclc_node_init_default(&node, "stm32_Rover_node", "", &support) != RCL_RET_OK) return false;

	microros_drill.drill_motorsCmd_msg.data.data     = microros_drill.drill_motorsCmd_buffer;
	microros_drill.drill_motorsCmd_msg.data.size     = 3;
	microros_drill.drill_motorsCmd_msg.data.capacity = 3;

	microros_drill.drill_sensor_feedback_msg.data.data     = microros_drill.drill_sensor_feedback_buffer;
	microros_drill.drill_sensor_feedback_msg.data.size     = 4;
	microros_drill.drill_sensor_feedback_msg.data.capacity = 4;

	sensor_msgs__msg__Imu__init(&imu_msg);
	imu_msg.header.frame_id = micro_ros_string_utilities_set(imu_msg.header.frame_id, "imu_link");

	static micro_ros_utilities_memory_conf_t conf;
	conf.max_string_capacity = 20;
	conf.max_ros2_type_sequence_capacity = 5;
	conf.max_basic_type_sequence_capacity = 5;
	conf.allocator = &allocator;

	micro_ros_utilities_create_message_memory(ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float64MultiArray), &EncoderMsg, conf);
	micro_ros_utilities_create_message_memory(ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32MultiArray), &WheelSpeedMsg, conf);

	if (rclc_publisher_init_default(&encoder_publisher, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float64MultiArray), "/wheel_encoder_Rev") != RCL_RET_OK) return false;
	if (rclc_publisher_init_default(&(microros_drill.drill_sensor_feedback_publisher), &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32MultiArray), "/drilling/sensor_feedback") != RCL_RET_OK) return false;
	if (rclc_publisher_init_default(&loadcell_publisher, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "load_cell_topic") != RCL_RET_OK) return false;
	if (rclc_publisher_init_default(&imu_publisher, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(sensor_msgs, msg, Imu), "/imu") != RCL_RET_OK) return false;

	if (rclc_subscription_init_best_effort(&WheelSub, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32MultiArray), "/Wheel_RadPerSec") != RCL_RET_OK) return false;
	if (rclc_subscription_init_best_effort(&(microros_drill.drill_motorsCmd_subscriber), &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32MultiArray), "/drilling/motors_cmd") != RCL_RET_OK) return false;

	if (rclc_executor_init(&executor, &support.context, MICROROS_EXECUTOR_HANDLES, &allocator) != RCL_RET_OK) return false;
	if (rclc_executor_add_subscription(&executor, &WheelSub, &WheelSpeedMsg, &Wheel_Velocity_callback, ON_NEW_DATA) != RCL_RET_OK) return false;
	if (rclc_executor_add_subscription(&executor, &(microros_drill.drill_motorsCmd_subscriber), &(microros_drill.drill_motorsCmd_msg), &drill_motorsCmd_callback, ON_NEW_DATA) != RCL_RET_OK) return false;

	microros_ready = 1;
	return true;
}

void microros_destroy_entities(void)
{
	microros_ready = 0;
	g_right_velocity_cmd = 0.0f;
	g_left_velocity_cmd  = 0.0f;

	rclc_executor_fini(&executor);
	rcl_publisher_fini(&encoder_publisher, &node);
	rcl_publisher_fini(&(microros_drill.drill_sensor_feedback_publisher), &node);
	rcl_publisher_fini(&loadcell_publisher, &node);
	rcl_publisher_fini(&imu_publisher, &node);
	rcl_subscription_fini(&WheelSub, &node);
	rcl_subscription_fini(&(microros_drill.drill_motorsCmd_subscriber), &node);
	rcl_node_fini(&node);
	rclc_support_fini(&support);
}

static void microros_setup_transport(void)
{
	rmw_uros_set_custom_transport(
		true, (void *)MICROROS_UART,
		cubemx_transport_open, cubemx_transport_close,
		cubemx_transport_write, cubemx_transport_read
	);
}

static void microros_setup_allocator(void)
{
	rcl_allocator_t freeRTOS_allocator = rcutils_get_zero_initialized_allocator();
	freeRTOS_allocator.allocate      = microros_allocate;
	freeRTOS_allocator.deallocate    = microros_deallocate;
	freeRTOS_allocator.reallocate    = microros_reallocate;
	freeRTOS_allocator.zero_allocate = microros_zero_allocate;
	rcutils_set_default_allocator(&freeRTOS_allocator);
}

static void microros_apply_command_watchdog(void)
{
	if (g_last_cmd_time != 0 && (xTaskGetTickCount() - g_last_cmd_time) > pdMS_TO_TICKS(WHEEL_CMD_TIMEOUT_MS))
	{
		g_right_velocity_cmd = 0.0f;
		g_left_velocity_cmd  = 0.0f;
	}
}

static void microros_publish_encoder_telemetry(int64_t time_ns)
{
	Wheels_ReadAccumulatedRevolutions(&right_rev, &left_rev);
	right_pos = right_rev * 2.0 * M_PI;
	left_pos  = left_rev  * 2.0 * M_PI;

	timestamp_sec = (double)time_ns / 1e9;
	EncoderMsg.data.size    = 5;
	EncoderMsg.data.data[0] = right_pos;
	EncoderMsg.data.data[1] = left_pos;
	EncoderMsg.data.data[2] = right_controller.measured_velocity;
	EncoderMsg.data.data[3] = left_controller.measured_velocity;
	EncoderMsg.data.data[4] = timestamp_sec;

	rcl_publish(&encoder_publisher, &EncoderMsg, NULL);
}

static void microros_publish_imu_telemetry(int64_t time_ns)
{
	imu_msg.header.stamp.sec     = (int32_t)(time_ns / 1000000000LL);
	imu_msg.header.stamp.nanosec = (uint32_t)(time_ns % 1000000000LL);

	if (xSemaphoreTake(IMUMutex, pdMS_TO_TICKS(5)) == pdTRUE)
	{
		const double deg_to_rad = M_PI / 180.0;
		imu_msg.orientation.w = g_bno055_data.quat.w;
		imu_msg.orientation.x = g_bno055_data.quat.x;
		imu_msg.orientation.y = g_bno055_data.quat.y;
		imu_msg.orientation.z = g_bno055_data.quat.z;

		imu_msg.angular_velocity.x = g_bno055_data.gyro[0] * deg_to_rad;
		imu_msg.angular_velocity.y = g_bno055_data.gyro[1] * deg_to_rad;
		imu_msg.angular_velocity.z = g_bno055_data.gyro[2] * deg_to_rad;

		imu_msg.linear_acceleration.x = g_bno055_data.lin_acc[0];
		imu_msg.linear_acceleration.y = g_bno055_data.lin_acc[1];
		imu_msg.linear_acceleration.z = g_bno055_data.lin_acc[2];
		xSemaphoreGive(IMUMutex);
	}
	rcl_publish(&imu_publisher, &imu_msg, NULL);
}

static void microros_publish_drill_telemetry(void)
{
	microros_drill.drill_sensor_feedback_buffer[0] = drill_auger_current;
	microros_drill.drill_sensor_feedback_buffer[1] = (float)drill_position / DRILL_ENCODER_PPR;
	microros_drill.drill_sensor_feedback_buffer[2] = drill_current_sensor.v_out;
	microros_drill.drill_sensor_feedback_buffer[3] = drill_current_weight/1000.0;

	rcl_publish(&(microros_drill.drill_sensor_feedback_publisher), &(microros_drill.drill_sensor_feedback_msg), NULL);
}

void microros_task(void *argument)
{
	(void)argument;
	microros_setup_transport();
	microros_setup_allocator();

	microros_state = MICROROS_WAITING_AGENT;
	uint32_t ping_counter = 0;
	TickType_t xLastWakeTime = xTaskGetTickCount();

	for (;;)
	{
		switch (microros_state)
		{
		case MICROROS_WAITING_AGENT:
			if (rmw_uros_ping_agent(50, 1) == RMW_RET_OK)
			{
				microros_state = MICROROS_CREATE_ENTITIES;
			}
			else
			{
				vTaskDelay(pdMS_TO_TICKS(100));
			}
			break;

		case MICROROS_CREATE_ENTITIES:
			if (microros_create_entities())
			{
				microros_state = MICROROS_AGENT_CONNECTED;
				ping_counter = 0;
				xLastWakeTime = xTaskGetTickCount();
			}
			else
			{
				microros_state = MICROROS_DESTROY_ENTITIES;
			}
			break;

		case MICROROS_AGENT_CONNECTED:
		{
			/* Periodic ping check every 2 seconds without blocking loop */
			if (++ping_counter >= AGENT_PING_EVERY_N_LOOPS)
			{
				ping_counter = 0;
				if (rmw_uros_ping_agent(30, 1) != RMW_RET_OK)
				{
					microros_state = MICROROS_DESTROY_ENTITIES;
					break;
				}
			}

			/* Non-blocking executor spin (1 ms timeout) */
			rclc_executor_spin_some(&executor, RCL_MS_TO_NS(1));

			microros_apply_command_watchdog();

			int64_t time_ns = rmw_uros_epoch_nanos();
			microros_publish_encoder_telemetry(time_ns);
			microros_publish_imu_telemetry(time_ns);
			microros_publish_drill_telemetry();

			/* Deterministic 10 Hz telemetry rate */
			vTaskDelayUntil(&xLastWakeTime, pdMS_TO_TICKS(100));
			break;
		}

		case MICROROS_DESTROY_ENTITIES:
			microros_destroy_entities();
			microros_state = MICROROS_WAITING_AGENT;
			break;
		}
	}
}
