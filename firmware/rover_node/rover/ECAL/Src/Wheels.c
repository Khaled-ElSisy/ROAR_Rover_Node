/**
 * @file    Wheels.c
 * @brief   Implementation of motor PWM and direction control.
 * @author  Jessica Jacob
 * @date    2026-04-22
 */

#include "Wheels.h"
#include <stddef.h>  // Included for NULL definition


/* Static Driver Context */
static EncoderConfig_t g_encoder_cfg = {
    .right_encoder_htim = NULL,
    .left_encoder_htim  = NULL,
    .ticks_per_rev      = 300.0 * 168.0
};

/* ============================================================================
 * Overflow-Immune Encoder Accumulator State
 *
 * Raw hardware timer counters wrap at their bit-width boundary:
 *   TIM2 (right): 32-bit, wraps at 4,294,967,295
 *   TIM3 (left):  16-bit, wraps at 65,535
 *
 * We track the previous raw reading and compute a signed delta using the
 * correct bit-width cast so that modular arithmetic handles the wrap.
 * The delta is accumulated into a 64-bit counter that will never overflow
 * in practice (~5.8 billion years at max encoder speed).
 * ============================================================================ */
static int64_t  s_right_accumulator        = 0;
static int64_t  s_left_accumulator         = 0;
static uint32_t s_right_prev_raw           = 0;
static uint16_t s_left_prev_raw            = 0;
static uint8_t  s_accumulators_initialized = 0;

/* ============================================================================
 * Function Implementations
 * ============================================================================ */

/**
 * @brief  Starts the hardware PWM signal for the motor channel.
 */
void Motor_Init(Motor_t *motor)
{
    // Safety Check: Avoid running if the motor structure pointer is empty
    if (motor == NULL || motor->htim == NULL)
    {
        return;
    }

    // Set initial duty cycle to 0 (Motor Off)
    __HAL_TIM_SET_COMPARE(motor->htim, motor->channel, 0);

    // Start generating PWM output on the specified channel
    HAL_TIM_PWM_Start(motor->htim, motor->channel);
}

/**
 * @brief  Calculates pulse width and sets direction pin according to DutyCycle.
 */
void Motor_setPWM(Motor_t *motor, float DutyCycle)
{
    // Safety Check: Avoid running if the motor structure pointer is empty
    if (motor == NULL || motor->htim == NULL || motor->dir_port == NULL)
    {
        return;
    }

    // 1. Clamp DutyCycle to stay strictly within valid bounds [-100.0%, +100.0%]
    if (DutyCycle > 100.0f)
    {
        DutyCycle = 100.0f;
    }
    else if (DutyCycle < -100.0f)
    {
        DutyCycle = -100.0f;
    }

    // 2. Fetch the maximum timer counter value (Auto-Reload Register / Period)
    uint32_t timer_period = __HAL_TIM_GET_AUTORELOAD(motor->htim);
    uint32_t pulse_width = 0;

    // 3. Set direction pin state and compute required PWM pulse width
    if (DutyCycle >= 0.0f)
    {
        // Forward Direction
        HAL_GPIO_WritePin(motor->dir_port, motor->dir_pin, GPIO_PIN_RESET);
        pulse_width = (uint32_t)((DutyCycle / 100.0f) * (float)timer_period);
    }
    else
    {
        // Reverse Direction
        HAL_GPIO_WritePin(motor->dir_port, motor->dir_pin, GPIO_PIN_SET);
        pulse_width = (uint32_t)((-DutyCycle / 100.0f) * (float)timer_period);
    }

    // 4. Update timer compare register to apply the new speed
    __HAL_TIM_SET_COMPARE(motor->htim, motor->channel, pulse_width);
}

void Wheels_Encoder_Init(const EncoderConfig_t *config)
{
    if (config != NULL)
    {
        g_encoder_cfg = *config;
    }

    /* Reset accumulator state so first call seeds from hardware */
    s_accumulators_initialized = 0;
    s_right_accumulator = 0;
    s_left_accumulator  = 0;
}

void Wheels_GetEncoderCounts(int64_t *out_right_count, int64_t *out_left_count)
{
    /* --- First-call initialization: seed previous raw values from hardware --- */
    if (!s_accumulators_initialized)
    {
        if (g_encoder_cfg.right_encoder_htim != NULL)
        {
            s_right_prev_raw = __HAL_TIM_GET_COUNTER(g_encoder_cfg.right_encoder_htim);
        }
        if (g_encoder_cfg.left_encoder_htim != NULL)
        {
            s_left_prev_raw = (uint16_t)__HAL_TIM_GET_COUNTER(g_encoder_cfg.left_encoder_htim);
        }
        s_accumulators_initialized = 1;
    }

    /* --- Right encoder: TIM2 is 32-bit --- */
    if (out_right_count != NULL && g_encoder_cfg.right_encoder_htim != NULL)
    {
        uint32_t raw = __HAL_TIM_GET_COUNTER(g_encoder_cfg.right_encoder_htim);

        /* Modular subtraction then cast to signed 32-bit handles 32-bit wrap */
        int32_t delta = (int32_t)(raw - s_right_prev_raw);
        s_right_prev_raw = raw;

        s_right_accumulator += (int64_t)delta;
        *out_right_count = s_right_accumulator;
    }

    /* --- Left encoder: TIM3 is 16-bit --- */
    if (out_left_count != NULL && g_encoder_cfg.left_encoder_htim != NULL)
    {
        uint16_t raw = (uint16_t)__HAL_TIM_GET_COUNTER(g_encoder_cfg.left_encoder_htim);

        /* Modular subtraction then cast to signed 16-bit handles 16-bit wrap */
        int16_t delta = (int16_t)(raw - s_left_prev_raw);
        s_left_prev_raw = raw;

        s_left_accumulator += (int64_t)delta;
        *out_left_count = s_left_accumulator;
    }
}

void Wheels_GetRevolutions(double *out_right_rev, double *out_left_rev)
{
    int64_t right_ticks = 0;
    int64_t left_ticks = 0;

    Wheels_GetEncoderCounts(&right_ticks, &left_ticks);

    if (out_right_rev != NULL)
    {
        *out_right_rev = (double)right_ticks / g_encoder_cfg.ticks_per_rev;
    }

    if (out_left_rev != NULL)
    {
        *out_left_rev = (double)left_ticks / g_encoder_cfg.ticks_per_rev;
    }
}

void Wheels_ReadAccumulatedCounts(int64_t *out_right_count, int64_t *out_left_count)
{
    uint32_t primask = __get_PRIMASK();
    __disable_irq();
    if (out_right_count != NULL)
    {
        *out_right_count = s_right_accumulator;
    }
    if (out_left_count != NULL)
    {
        *out_left_count = s_left_accumulator;
    }
    __set_PRIMASK(primask);
}

void Wheels_ReadAccumulatedRevolutions(double *out_right_rev, double *out_left_rev)
{
    int64_t right_ticks = 0;
    int64_t left_ticks = 0;
    Wheels_ReadAccumulatedCounts(&right_ticks, &left_ticks);

    if (out_right_rev != NULL)
    {
        *out_right_rev = (double)right_ticks / g_encoder_cfg.ticks_per_rev;
    }

    if (out_left_rev != NULL)
    {
        *out_left_rev = (double)left_ticks / g_encoder_cfg.ticks_per_rev;
    }
}
