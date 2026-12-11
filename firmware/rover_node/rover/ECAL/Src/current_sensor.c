/*
 * current_sensor.c
 *
 *  Created on: Jul 24, 2026
 *      Author: zezo6
 */

#include "current_sensor.h"

extern void Error_Handler(void);

void CurrentSensor_Init(CurrentSensor_t sensor, ADC_HandleTypeDef *hadc)
{
	uint32_t sum = 0;
	for (uint8_t i = 0; i < 100; i++)
	{
		HAL_ADC_Start(hadc);
		HAL_ADC_PollForConversion(hadc, HAL_MAX_DELAY);
		sum += HAL_ADC_GetValue(hadc);
	}
	sensor.initial_offset = sum / 100;
}
