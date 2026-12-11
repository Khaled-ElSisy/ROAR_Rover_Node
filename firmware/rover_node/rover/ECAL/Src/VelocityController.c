/**
 * @file    VelocityController.c
 * @brief   PID calculation and encoder velocity processing logic.
 * @author  Jessica Jacob
 * @date    2026-07-16
 */

#include "VelocityController.h"
#include "VelocityController_Config.h"
#include <stddef.h>  // Included for NULL safety check

/* ============================================================================
 * Function Implementations
 * ============================================================================ */

/**
 * @brief Resets inner loop variables to initial state.
 */
void VC_Init(VelocityController_t *controller)
{
    if (controller == NULL)
    {
        return;
    }

    controller->target_velocity = 0.0f;
    controller->measured_velocity = 0.0f;

    controller->kp = VC_KP;
    controller->ki = VC_KI;
    controller->kd = VC_KD;

    controller->integral = 0.0f;
    controller->previous_error = 0.0f;

    controller->output_pwm = 0.0f;

    controller->previous_encoder_count = 0;
}

/**
 * @brief Clamps desired target speed within system safety bounds.
 */
void VC_SetTargetVelocity(VelocityController_t *controller, float target_velocity)
{
    if (controller == NULL)
    {
        return;
    }

    // Clamp Target Velocity to +/- VC_MAX_VELOCITY_RAD_S
    if (target_velocity > VC_MAX_VELOCITY_RAD_S)
    {
        target_velocity = VC_MAX_VELOCITY_RAD_S;
    }
    else if (target_velocity < -VC_MAX_VELOCITY_RAD_S)
    {
        target_velocity = -VC_MAX_VELOCITY_RAD_S;
    }

    controller->target_velocity = target_velocity;
}

/**
 * @brief Updates controller output using current encoder position feedback.
 */
float VC_Update(VelocityController_t *controller, int64_t encoder_count)
{
    if (controller == NULL)
    {
        return 0.0f;
    }

    // 1. Calculate signed encoder pulse count difference (overflow-immune via 64-bit accumulators)
    int32_t delta_count = (int32_t)(encoder_count - controller->previous_encoder_count);
    controller->previous_encoder_count = encoder_count;

    // 2. Convert raw pulse delta to wheel rotation angle in radians
    float counts_per_wheel_rev = VC_ENCODER_CPR * VC_GEAR_RATIO;
    float delta_theta = ((float)delta_count * 2.0f * M_PI) / counts_per_wheel_rev;

    // 3. Compute real-time angular velocity [rad/s]
    controller->measured_velocity = delta_theta / VC_CONTROL_PERIOD_S;

    // 4. Calculate tracking error
    float error = controller->target_velocity - controller->measured_velocity;

    // 5. Accumulate Integral Term with Anti-Windup Clamping
    controller->integral += (error * VC_CONTROL_PERIOD_S);
    if (controller->integral > VC_MAX_INTEGRAL)
    {
        controller->integral = VC_MAX_INTEGRAL;
    }
    else if (controller->integral < -VC_MAX_INTEGRAL)
    {
        controller->integral = -VC_MAX_INTEGRAL;
    }

    // 6. Calculate Derivative Term
    float derivative = (error - controller->previous_error) / VC_CONTROL_PERIOD_S;
    controller->previous_error = error;

    // 7. Calculate raw PID Output
    float output = (controller->kp * error) +
                   (controller->ki * controller->integral) +
                   (controller->kd * derivative);

    // 8. Output PWM Saturation [-100.0%, +100.0%]
    if (output > VC_MAX_PWM)
    {
        output = VC_MAX_PWM;
    }
    else if (output < VC_MIN_PWM)
    {
        output = VC_MIN_PWM;
    }

    // 9. Store and return PWM command output
    controller->output_pwm = output;

    return output;
}
