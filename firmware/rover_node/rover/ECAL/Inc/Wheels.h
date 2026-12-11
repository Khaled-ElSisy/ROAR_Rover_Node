/**
 * @file    Wheels.h
 * @brief   Motor Driver Abstraction for Rover Wheels.
 * @author  Jessica Jacob
 * @date    2026-04-22
 *
 * @note    HANDOFF NOTE FOR FUTURE TEAMS:
 *          - This file defines the structure for controlling a single motor via PWM.
 *          - Set speed using Motor_setPWM() with values from -100.0 (full reverse)
 *            to +100.0 (full forward).
 */

#ifndef ROVER_ECAL_INC_WHEELS_H_
#define ROVER_ECAL_INC_WHEELS_H_

#include "stm32f4xx_hal.h"
#include "tim.h"
#include <stdint.h>

/* ============================================================================
 * Structures
 * ============================================================================ */

/**
 * @brief Represents a single motor connected to a Timer PWM channel and Direction GPIO pin.
 */
typedef struct {
    TIM_HandleTypeDef *htim;     /**< Timer handle (e.g., &htim1) */
    uint32_t channel;            /**< Timer channel (e.g., TIM_CHANNEL_1) */
    GPIO_TypeDef *dir_port;      /**< GPIO Port for direction (e.g., GPIOA) */
    uint16_t dir_pin;            /**< GPIO Pin for direction (e.g., GPIO_PIN_0) */
} Motor_t;
/**
 * @brief Configuration structure for system encoders.
 */
typedef struct
{
    TIM_HandleTypeDef *right_encoder_htim; /**< Hardware timer handle for right wheel encoder */
    TIM_HandleTypeDef *left_encoder_htim;  /**< Hardware timer handle for left wheel encoder */
    double ticks_per_rev;                  /**< Calculated ticks per output revolution */
} EncoderConfig_t;

/* ============================================================================
 * Public Function Prototypes
 * ============================================================================ */

/**
 * @brief  Initializes and starts the PWM output for a motor.
 * @param  motor Pointer to the motor configuration struct.
 */
void Motor_Init(Motor_t *motor);

/**
 * @brief  Sets motor speed and direction.
 * @param  motor     Pointer to the motor configuration struct.
 * @param  DutyCycle Speed percentage from -100.0 (full reverse) to 100.0 (full forward).
 */
void Motor_setPWM(Motor_t *motor, float DutyCycle);

/**
 * @brief  Initializes the encoder driver binding.
 * @param  config Pointer to configured EncoderConfig_t instance.
 */
void Wheels_Encoder_Init(const EncoderConfig_t *config);

/**
 * @brief  Retrieves total continuous overflow-immune hardware encoder counts.
 * @param  out_right_count Pointer to output 64-bit right encoder ticks.
 * @param  out_left_count  Pointer to output 64-bit left encoder ticks.
 */
void Wheels_GetEncoderCounts(int64_t *out_right_count, int64_t *out_left_count);

/**
 * @brief  Retrieves calculated revolutions for right and left wheels.
 * @param  out_right_rev Pointer to store right wheel revolutions.
 * @param  out_left_rev  Pointer to store left wheel revolutions.
 */
void Wheels_GetRevolutions(double *out_right_rev, double *out_left_rev);

/**
 * @brief  Thread-safely reads accumulated counts (copied under critical section).
 */
void Wheels_ReadAccumulatedCounts(int64_t *out_right_count, int64_t *out_left_count);

/**
 * @brief  Thread-safely reads accumulated revolutions (copied under critical section).
 */
void Wheels_ReadAccumulatedRevolutions(double *out_right_rev, double *out_left_rev);

#endif /* ROVER_ECAL_INC_WHEELS_H_ */
