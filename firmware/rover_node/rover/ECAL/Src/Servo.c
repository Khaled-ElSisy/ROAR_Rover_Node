/*
 * Servo.c
 *
 *  Created on: Feb 2, 2026
 *      Author: Jessica Jacob
 */

#include "Servo.h"


HAL_StatusTypeDef Servo_Init(Servo_HandleTypeDef *servo)
{
    if (servo == NULL)
        return HAL_ERROR;

    return HAL_TIM_PWM_Start(servo->htim, servo->channel);
}

HAL_StatusTypeDef Servo_SetPulse(Servo_HandleTypeDef *servo,
                                 uint16_t pulse)
{
    if (servo == NULL)
        return HAL_ERROR;

    if (pulse < servo->minPulse)
        pulse = servo->minPulse;

    if (pulse > servo->maxPulse)
        pulse = servo->maxPulse;

    __HAL_TIM_SET_COMPARE(servo->htim,
                          servo->channel,
                          pulse);

    return HAL_OK;
}

HAL_StatusTypeDef Servo_SetAngle(Servo_HandleTypeDef *servo,
                                 uint8_t angle)
{
    uint32_t pulse;

    if (servo == NULL)
        return HAL_ERROR;

    if (angle > SERVO_MAX_ANGLE)
        angle = SERVO_MAX_ANGLE;

    pulse = servo->minPulse +
            ((uint32_t)(servo->maxPulse - servo->minPulse)
             * angle) / SERVO_MAX_ANGLE;

    return Servo_SetPulse(servo, (uint16_t)pulse);
}
