/**
 * @file    hx711.h
 * @brief   ECU Abstraction Layer (ECAL) driver for HX711 24-Bit ADC / Load Cell.
 * @author  Adel Raef, Hassan Khaled
 * @date    2026-02-11
 *
 * @note    HANDOFF NOTE FOR FUTURE TEAMS:
 *          1. Define an instance of HX711_t with assigned GPIO pins and microsecond timer.
 *          2. Call HX711_Init() once at startup.
 *          3. Perform Tare with HX711_Tare() (empty scale).
 *          4. Read calibrated weight in grams/kg using HX711_GetWeight().
 */

#ifndef ROVER_ECAL_INC_HX711_H_
#define ROVER_ECAL_INC_HX711_H_

#include "stm32f4xx_hal.h"

/* ============================================================================
 * Hardware Struct Definition
 * ============================================================================ */

/**
 * @brief Configuration structure for an HX711 Load Cell module instance.
 */
typedef struct {
    GPIO_TypeDef *data_port;    /**< GPIO Port for Data pin (DT) */
    uint16_t data_pin;          /**< GPIO Pin for Data pin (DT) */

    GPIO_TypeDef *clk_port;     /**< GPIO Port for Serial Clock pin (SCK) */
    uint16_t clk_pin;           /**< GPIO Pin for Serial Clock pin (SCK) */

    TIM_HandleTypeDef *htim;    /**< Timer used for microsecond delay (e.g., &htim2) */

    int32_t tare_offset;        /**< Zero-offset baseline reading */
    float scale_factor;         /**< Calibration scale factor (raw units -> real units) */
} HX711_t;

/* ============================================================================
 * Public Function Prototypes
 * ============================================================================ */

/**
 * @brief  Initializes the HX711 module pins and starts microsecond timer.
 * @param  dev Pointer to the HX711 configuration struct.
 */
void HX711_Init(HX711_t *dev);

/**
 * @brief  Reads the raw 24-bit ADC value from the HX711.
 * @param  dev Pointer to the HX711 configuration struct.
 * @return 24-bit signed raw integer value, or 0 on timeout.
 */
int32_t HX711_ReadRaw(HX711_t *dev);

/**
 * @brief  Tares the scale (sets current raw reading as zero weight offset).
 * @param  dev Pointer to the HX711 configuration struct.
 * @param  samples Number of raw readings to average for tare.
 */
void HX711_Tare(HX711_t *dev, uint8_t samples);

/**
 * @brief  Calculates and sets the calibration scale factor.
 * @param  dev          Pointer to the HX711 configuration struct.
 * @param  known_weight The actual physical weight placed on the scale.
 * @param  samples      Number of raw readings to average during calibration.
 */
void HX711_Calibrate(HX711_t *dev, float known_weight, uint8_t samples);

/**
 * @brief  Calculates final weight after applying tare offset and scale factor.
 * @param  dev Pointer to the HX711 configuration struct.
 * @return Calculated weight in calibrated units (e.g., grams or kg).
 */
float HX711_GetWeight(HX711_t *dev);

#endif /* ROVER_ECAL_INC_HX711_H_ */
