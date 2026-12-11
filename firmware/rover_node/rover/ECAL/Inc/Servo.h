 /*
 * Servo.h
 *
 *  Created on: Feb 2, 2026
 *      Author: Jessica Jacob
 */

#define Drill_SERVO_TIMER &htim12
#define Drill_SERVO_CHANNEL TIM_CHANNEL_1

#ifndef SERVO_H_
#define SERVO_H_

#include "stm32f4xx_hal.h"
#include <stdint.h>

/* Servo pulse widths in microseconds */
#define SERVO_MIN_PULSE_US      250U
#define SERVO_CENTER_PULSE_US   725U
#define SERVO_MAX_PULSE_US      1200U

#define SERVO_MIN_ANGLE         0U
#define SERVO_MAX_ANGLE         180U

typedef struct
{
    TIM_HandleTypeDef *htim;
    uint32_t channel;

    uint16_t minPulse;
    uint16_t maxPulse;
} Servo_HandleTypeDef;

/* API */
HAL_StatusTypeDef Servo_Init(Servo_HandleTypeDef *servo);

HAL_StatusTypeDef Servo_SetAngle(Servo_HandleTypeDef *servo,
                                 uint8_t angle);

HAL_StatusTypeDef Servo_SetPulse(Servo_HandleTypeDef *servo,
                                 uint16_t pulse);

#endif
