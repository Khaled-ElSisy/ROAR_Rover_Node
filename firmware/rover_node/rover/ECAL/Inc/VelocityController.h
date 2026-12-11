/**
 * @file    VelocityController.h
 * @brief   Closed-loop PID Velocity Controller for Rover Wheels.
 * @author  Jessica Jacob
 * @date    2026-07-16
 *
 * @note    HANDOFF NOTE FOR FUTURE TEAMS:
 *          1. Initialize the structure using VC_Init().
 *          2. Set your desired speed using VC_SetTargetVelocity() in rad/s.
 *          3. Periodically call VC_Update() with the raw hardware encoder count.
 */

#ifndef ROVER_ECAL_INC_VELOCITYCONTROLLER_H_
#define ROVER_ECAL_INC_VELOCITYCONTROLLER_H_

#include <stdint.h>

/* ============================================================================
 * Structures
 * ============================================================================ */

/**
 * @brief Holds states, gains, and calculations for a single velocity PID loop.
 */
typedef struct
{
    float target_velocity;             /**< Desired velocity target [rad/s] */
    float measured_velocity;           /**< Calculated real velocity [rad/s] */

    float kp;                          /**< Proportional Gain */
    float ki;                          /**< Integral Gain */
    float kd;                          /**< Derivative Gain */

    float integral;                    /**< Accumulated Error Integral */
    float previous_error;              /**< Previous Loop Error (for derivative term) */

    float output_pwm;                  /**< Calculated PWM command [-100.0% to 100.0%] */

    int64_t previous_encoder_count;    /**< Raw encoder count snapshot from previous loop */

} VelocityController_t;

/* ============================================================================
 * Public Function Prototypes
 * ============================================================================ */

/**
 * @brief  Initializes controller instance variables and sets default PID gains.
 * @param  controller Pointer to controller state structure.
 */
void VC_Init(VelocityController_t *controller);

/**
 * @brief  Sets and clamps target speed.
 * @param  controller      Pointer to controller state structure.
 * @param  target_velocity Target angular velocity in [rad/s].
 */
void VC_SetTargetVelocity(VelocityController_t *controller, float target_velocity);

/**
 * @brief  Executes one iteration of PID calculation.
 * @param  controller    Pointer to controller state structure.
 * @param  encoder_count Current reading from hardware encoder timer.
 * @return Computed PWM Duty Cycle Output [-100.0% to +100.0%].
 */
float VC_Update(VelocityController_t *controller, int64_t encoder_count);

#endif /* ROVER_ECAL_INC_VELOCITYCONTROLLER_H_ */
