/**
 * @file    VelocityController_Config.h
 * @brief   Configuration parameters for PID Velocity Controller (Gains, Hardware parameters, Limits).
 * @author  Jessica Jacob
 * @date    2026-07-16
 *
 * @note    HANDOFF NOTE FOR FUTURE TEAMS:
 *          - Tune PID gains (VC_KP, VC_KI, VC_KD) here based on physical motor response testing.
 *          - Match VC_CONTROL_PERIOD_S to the FreeRTOS task delay calling VC_Update().
 */

#ifndef ROVER_ECAL_INC_VELOCITYCONTROLLER_CONFIG_H_
#define ROVER_ECAL_INC_VELOCITYCONTROLLER_CONFIG_H_

/* ============================================================================
 * Encoder & Mechanical Configuration
 * ============================================================================ */

#define VC_ENCODER_CPR             (300.0f*2.0f)    /**< Encoder Counts Per Revolution */
#define VC_GEAR_RATIO              168.0f    /**< Gearbox Reduction Ratio */
#define VC_WHEEL_RADIUS_M          0.35f     /**< Wheel Radius in Meters */

/* ============================================================================
 * Control Loop & Limits Configuration
 * ============================================================================ */

#define VC_CONTROL_PERIOD_S        0.01f     /**< Loop Execution Period in Seconds (e.g., 0.01s = 100Hz) */
#define VC_MAX_VELOCITY_RAD_S      50.0f     /**< Maximum allowed target angular velocity [rad/s] */

#define VC_MAX_PWM                 100.0f    /**< Upper Duty Cycle Limit [%] */
#define VC_MIN_PWM                -100.0f    /**< Lower Duty Cycle Limit [%] */
#define VC_MAX_INTEGRAL            50.0f     /**< Anti-windup clamp for integral term */

/* ============================================================================
 * Default PID Gains
 * ============================================================================ */

#define VC_KP                      32.0f      /**< Proportional Gain */
#define VC_KI                      0.0f       /**< Integral Gain */
#define VC_KD                      0.0f       /**< Derivative Gain */

/* Math Constants Safety Guard */
#ifndef M_PI
#define M_PI                       3.14159265358979323846f
#endif

#endif /* ROVER_ECAL_INC_VELOCITYCONTROLLER_CONFIG_H_ */
