/*
 * Drill.c
 *
 *  Created on: Dec 10, 2025
 *      Author: Khaled ElSisy
 */

#include "main.h"
#include "Drill.h"
#include "Servo.h"

#define abs(__X__) ((__X__<0)?(-1*__X__):__X__)

float drill_auger_current = 0;
int16_t drill_position = 0;
float drill_current_height = 12.34;
float drill_current_weight = 56.78;

extern UART_HandleTypeDef huart1;
extern TIM_HandleTypeDef htim5;
extern TIM_HandleTypeDef htim4;
extern TIM_HandleTypeDef htim12;

Servo_HandleTypeDef drill_servo;

void Drill_Init()
{

#ifdef DRILL_CYTRON
	HAL_TIM_Encoder_Start(&htim4, TIM_CHANNEL_ALL);
	HAL_TIM_PWM_Start(Drill_Timer, Drill_Auger_Channel);
	HAL_TIM_PWM_Start(Drill_Timer, Drill_Drill_Channel);
#endif

	drill_servo.htim = Drill_SERVO_TIMER;
	drill_servo.channel = Drill_SERVO_CHANNEL;

	drill_servo.minPulse = SERVO_MIN_PULSE_US;
	drill_servo.maxPulse = SERVO_MAX_PULSE_US;

	Servo_Init(&drill_servo);

}

void Drill_setAugerDutyCycle(int16_t dutyCycle)
{

	if (dutyCycle > 1023) dutyCycle = 1023;
	if (dutyCycle < -1023) dutyCycle = -1023;

	HAL_GPIO_WritePin(Drill_Auger_DIR_GPIO, Drill_Auger_DIR_Pin, (dutyCycle < 0));

	__HAL_TIM_SET_COMPARE(Drill_Timer, Drill_Auger_Channel, abs(dutyCycle));

}

void Drill_setDrillDutyCycle(int16_t dutyCycle)
{

	if (dutyCycle > 1023) dutyCycle = 1023;
	if (dutyCycle < -1023) dutyCycle = -1023;

	HAL_GPIO_WritePin(Drill_Drill_DIR_GPIO, Drill_Drill_DIR_Pin, (dutyCycle < 0));

	__HAL_TIM_SET_COMPARE(Drill_Timer, Drill_Drill_Channel, abs(dutyCycle));

}
