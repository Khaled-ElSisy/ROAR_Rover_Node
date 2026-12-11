/*
 * current_sensor.h
 *
 *  Created on: Jul 24, 2026
 *      Author: zezo6
 */

#ifndef INC_CURRENT_SENSOR_H_
#define INC_CURRENT_SENSOR_H_


#include "stm32f4xx_hal.h"

/* User-configurable sensor parameters ---------------------------------------*/

#define CURRENT_SENSOR_ADC_VREF			3.3f    //ADC logic voltage
#define CURRENT_SENSOR_ADC_MAXCOUNT		4095.0f
#define CURRENT_SENSOR_DIVIDER_GAIN		1.5f    //undoing external voltage divider (10k/20k -> x1.5)
#define CURRENT_SENSOR_SENSITIVITY		0.100f  //ACS712 sensitivity in V/A
#define CURRENT_SENSOR_CALIB_SAMPLES	500
#define DRILL_CURRENT_ADC_H				&hadc1

typedef struct {
	float v_out;
	uint16_t initial_offset;
} CurrentSensor_t;

void CurrentSensor_Init(CurrentSensor_t sensor, ADC_HandleTypeDef *hadc);


#endif /* INC_CURRENT_SENSOR_H_ */
