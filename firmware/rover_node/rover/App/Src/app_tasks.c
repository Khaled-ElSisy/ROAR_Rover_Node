/**
 * @file    app_tasks.c
 * @brief   Application Layer FreeRTOS Task Implementations.
 * @author  Jessica Jacob
 */

#include "app_tasks.h"
#include "Adafruit_BNO055.h"
#include "VelocityController.h"
#include "VelocityController_Config.h"
#include "Wheels.h"
#include "hx711.h"
#include "Drill.h"
#include "current_sensor.h"
#include "Servo.h"

#include "gpio.h"
#include "i2c.h"
#include "main.h"
#include "tim.h"

/* ============================================================================
 * Global Variables & Synchronization Handles
 * ============================================================================ */

extern TIM_HandleTypeDef htim2;
extern TIM_HandleTypeDef htim3;
extern TIM_HandleTypeDef htim4;

extern ADC_HandleTypeDef hadc1;

TaskHandle_t drill_sensors_task_h;
TaskHandle_t drill_loadcell_task_h;

SemaphoreHandle_t IMUMutex = NULL;
QueueHandle_t MotorQueue = NULL;
BNO055_Data_t g_bno055_data;
HX711_t drill_load_cell;
CurrentSensor_t drill_current_sensor;

extern Servo_HandleTypeDef drill_servo;
extern int16_t drill_position;
extern float drill_current_weight;

// Khalood's variables
float encoder_tick_prev = 0;
float encoder_tick_per_sec = 0;
float rad_per_sec = 0;

/* External velocity targets set by micro-ROS subscriber callbacks */
extern volatile float g_right_velocity_cmd;
extern volatile float g_left_velocity_cmd;
extern volatile TickType_t g_last_cmd_time;

/* Local Controller & Motor Handles */
VelocityController_t left_controller;
VelocityController_t right_controller;

static Motor_t right_wheel = {
		.htim = &htim14,
		.channel = TIM_CHANNEL_1,
		.dir_port = Right_Wheel_Dir_GPIO_Port,
		.dir_pin = Right_Wheel_Dir_Pin
};

static Motor_t left_wheel = {
		.htim = &htim8,
		.channel = TIM_CHANNEL_1,
		.dir_port = Left_Wheel_Dir_GPIO_Port,
		.dir_pin = Left_Wheel_Dir_Pin
};

/* ============================================================================
 * Public Function Implementations
 * ============================================================================ */

void App_Tasks_Create(void)
{
	/* 1. Create Synchronization Primitives */
	IMUMutex = xSemaphoreCreateMutex();
	if (IMUMutex == NULL)
	{
		Error_Handler();
	}

	xTaskCreate(Drill_Sensors_Task, "DrillSensors", 512, NULL, 2, &drill_sensors_task_h);

	xTaskCreate(Drill_LoadCell_Task, "DrillLoadCell", 512, NULL, 2, &drill_loadcell_task_h);

	/* 2. Create IMU Task (Stack: 512 words / 2048 bytes, Priority: 2) */
	if(xTaskCreate(IMU_Task,"IMU_Task",1024,NULL,2,NULL)==pdFAIL)
	{
		while(1);
	}

	/* 3. Create Velocity Control Task (Stack: 256 words / 1024 bytes, Priority: 2) */
	if(xTaskCreate(Wheel_SetVelocity,"Wheel_SetVelocity",1024,NULL,2,NULL) == pdFAIL)
	{
		while(1);
	}

}

void Drill_Sensors_Task(void *argument)
{
	Drill_Init();
	CurrentSensor_Init(drill_current_sensor, DRILL_CURRENT_ADC_H);
	for (;;)
	{
		HAL_ADC_Start_IT(DRILL_CURRENT_ADC_H);
		drill_position = __HAL_TIM_GET_COUNTER(&htim4);
		vTaskDelay(50);
	}
}

void IMU_Task(void *argument)
{
	Adafruit_BNO055_Init(&hi2c1, 55, BNO055_ADDRESS_A);
	Adafruit_BNO055_Begin(OPERATION_MODE_NDOF);

	TickType_t xLastWakeTime = xTaskGetTickCount();
	while(1)
	{
//		HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_2);

		Quaternion q;
		double gyro[3];
		double lin_acc[3];
		/* Read raw sensor data */
		Adafruit_BNO055_GetQuat(&q);
		Adafruit_BNO055_GetVector(VECTOR_GYROSCOPE, gyro);
		Adafruit_BNO055_GetVector(VECTOR_LINEARACCEL, lin_acc);

		if (xSemaphoreTake(IMUMutex, pdMS_TO_TICKS(5)) == pdTRUE)
		{
			g_bno055_data.quat = q;
			g_bno055_data.gyro[0] = gyro[0];
			g_bno055_data.gyro[1] = gyro[1];
			g_bno055_data.gyro[2] = gyro[2];
			g_bno055_data.lin_acc[0] = lin_acc[0];
			g_bno055_data.lin_acc[1] = lin_acc[1];
			g_bno055_data.lin_acc[2] = lin_acc[2];
			xSemaphoreGive(IMUMutex);
		}

		vTaskDelayUntil(&xLastWakeTime, pdMS_TO_TICKS(100));

	}
}

void Wheel_SetVelocity(void *argument)
{
	(void)argument;

	/* 1. Initialize Encoders Configuration */
	EncoderConfig_t enc_config = {
			.right_encoder_htim = &htim2,
			.left_encoder_htim  = &htim3,
			.ticks_per_rev      = VC_ENCODER_CPR * VC_GEAR_RATIO
	};
	Wheels_Encoder_Init(&enc_config);

	/* 2. Start Motor Outputs via Wheels Driver */
	Motor_Init(&left_wheel);
	Motor_Init(&right_wheel);

	/* 3. Start Encoder Hardware Timers using configured handles */
	HAL_TIM_Encoder_Start(enc_config.right_encoder_htim, TIM_CHANNEL_ALL);
	HAL_TIM_Encoder_Start(enc_config.left_encoder_htim, TIM_CHANNEL_ALL);

	/* 4. Initialize Velocity Controllers */
	VC_Init(&left_controller);
	VC_Init(&right_controller);

	/* 5. Synchronize Initial Encoder Counts */
	int64_t initial_right = 0;
	int64_t initial_left  = 0;
	Wheels_GetEncoderCounts(&initial_right, &initial_left);

	right_controller.previous_encoder_count = initial_right;
	left_controller.previous_encoder_count  = initial_left;

	TickType_t lastWakeTime = xTaskGetTickCount();

	for (;;)
	{
		/* 0. Safe State Watchdog: If no new commands received for 500ms, stop motors */
		if ((xTaskGetTickCount() - g_last_cmd_time) > pdMS_TO_TICKS(500))
		{
//			g_left_velocity_cmd = 0.0f;
//			g_right_velocity_cmd = 0.0f;
		}

		/* 1. Update Target Velocities */
		VC_SetTargetVelocity(&left_controller, g_left_velocity_cmd);
		VC_SetTargetVelocity(&right_controller, g_right_velocity_cmd);

		/* 2. Read Encoders via Abstracted Driver API */
		int64_t right_count = 0;
		int64_t left_count  = 0;
		Wheels_GetEncoderCounts(&right_count, &left_count);

		/* 3. Execute Closed-Loop Velocity Controllers */
		float left_pwm  = VC_Update(&left_controller, left_count);
		float right_pwm = VC_Update(&right_controller, right_count);

		/* 4. Drive Motors via Wheels Driver API */
		Motor_setPWM(&left_wheel, left_pwm);
		Motor_setPWM(&right_wheel, right_pwm);

		/* 5. Fixed Period Execution (100 Hz) */
		vTaskDelayUntil(&lastWakeTime, pdMS_TO_TICKS(10));
	}
}

void Drill_LoadCell_Task(void *argument)
{
	drill_load_cell.data_port = GPIOC;
	drill_load_cell.data_pin = GPIO_PIN_9;
	drill_load_cell.clk_port = GPIOC;
	drill_load_cell.clk_pin = GPIO_PIN_8;
	drill_load_cell.htim = &htim6;

	HX711_Init(&drill_load_cell);
	HX711_Tare(&drill_load_cell, 25);
	for (;;)
	{
		if (HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_13))
		{
			HX711_Tare(&drill_load_cell, 25);
		}
		drill_current_weight = HX711_GetWeight(&drill_load_cell);
		vTaskDelay(pdMS_TO_TICKS(100));
	}
}
//
//void New_Task(void* argument)
//{
//	EncoderConfig_t enc_config = {
//				.right_encoder_htim = &htim2,
//				.left_encoder_htim  = &htim3,
//				.ticks_per_rev      = 300.0 * 4.0 * 168.0
//	};
//	Wheels_Encoder_Init(&enc_config);
//	int64_t init_right = 0;
//	int64_t init_left  = 0;
//
//	for(;;)
//	{
//			Wheels_GetEncoderCounts(&init_right, &init_left);
//	}
//}
