/**
 * @file    hx711.c
 * @brief   Implementation of HX711 24-bit load cell driver.
 * @author  Adel Raef, Hassan Khaled, Jessica Jacob
 * @date    2026-02-11
 */

#include "hx711.h"
#include <stddef.h>  // Included for NULL safety check

/* ============================================================================
 * Private Helper Functions
 * ============================================================================ */

/**
 * @brief Blocking microsecond delay using peripheral hardware timer counter.
 */
static void HX711_DelayUs(HX711_t *dev, uint16_t delay)
{
    if (dev == NULL || dev->htim == NULL)
    {
        return;
    }

    __HAL_TIM_SET_COUNTER(dev->htim, 0);
    while (__HAL_TIM_GET_COUNTER(dev->htim) < delay);
}

/* ============================================================================
 * Public Function Implementations
 * ============================================================================ */

/**
 * @brief Configures initial pin states and powers on HX711 chip.
 */
void HX711_Init(HX711_t *dev)
{
    if (dev == NULL || dev->htim == NULL || dev->data_port == NULL || dev->clk_port == NULL)
    {
        return;
    }

    // Set default initial calibration parameters
    dev->tare_offset = 0;
    dev->scale_factor = 1.0f;

    // Start timer for microsecond delays
    HAL_TIM_Base_Start(dev->htim);

    // Pulse SCK HIGH to reset / power-down, then LOW to wake up
    HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_SET);
    HAL_Delay(10);
    HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_RESET);
    HAL_Delay(10);
}

/**
 * @brief Bit-bangs 24-bit SPI reading from HX711 data line.
 */
int32_t HX711_ReadRaw(HX711_t *dev)
{
    if (dev == NULL || dev->data_port == NULL || dev->clk_port == NULL)
    {
        return 0;
    }

    uint32_t raw_data = 0;
    uint32_t start_time = HAL_GetTick();

    // 1. Wait for DT pin to go LOW (indicates data is ready to read)
    while (HAL_GPIO_ReadPin(dev->data_port, dev->data_pin) == GPIO_PIN_SET)
    {
        // 200ms Timeout guard to prevent blocking forever if sensor disconnects
        if ((HAL_GetTick() - start_time) > 200)
        {
            return 0;
        }
    }

    // 2. Read 24 bits bit-by-bit
    for (uint8_t i = 0; i < 24; i++)
    {
        HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_SET);
        HX711_DelayUs(dev, 1);

        raw_data <<= 1;

        HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_RESET);
        HX711_DelayUs(dev, 1);

        if (HAL_GPIO_ReadPin(dev->data_port, dev->data_pin) == GPIO_PIN_SET)
        {
            raw_data++;
        }
    }

    // 3. 25th pulse sets Gain = 128 for next conversion cycle
    HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_SET);
    HX711_DelayUs(dev, 1);
    HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_RESET);
    HX711_DelayUs(dev, 1);

    // 4. Proper 24-bit signed 2's complement sign extension
    if (raw_data & 0x800000)
    {
        raw_data |= 0xFF000000;
    }

    return (int32_t)raw_data;
}

/**
 * @brief Sets zero baseline value.
 */
void HX711_Tare(HX711_t *dev, uint8_t samples)
{
    if (dev == NULL || samples == 0)
    {
        return;
    }

    int64_t sum = 0;
    for (uint8_t i = 0; i < samples; i++)
    {
        sum += HX711_ReadRaw(dev);
    }

    dev->tare_offset = (int32_t)(sum / samples);
}

/**
 * @brief Calculates scaling coefficient given a known mass.
 */
void HX711_Calibrate(HX711_t *dev, float known_weight, uint8_t samples)
{
    if (dev == NULL || samples == 0 || known_weight == 0.0f)
    {
        return;
    }

    int64_t sum = 0;
    for (uint8_t i = 0; i < samples; i++)
    {
        sum += HX711_ReadRaw(dev);
    }

    int32_t raw_average = (int32_t)(sum / samples);
    int32_t net_raw = raw_average - dev->tare_offset;

    if (net_raw != 0)
    {
        dev->scale_factor = known_weight / (float)net_raw;
    }
}

/**
 * @brief Converts raw reading to final weight output.
 */
float HX711_GetWeight(HX711_t *dev)
{
    if (dev == NULL)
    {
        return 0.0f;
    }

    int32_t raw_val = HX711_ReadRaw(dev);
    int32_t net_val = raw_val - dev->tare_offset;

    return ((float)net_val * dev->scale_factor);
}
