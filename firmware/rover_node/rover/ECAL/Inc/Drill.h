/*
 * Drill.h
 *
 *  Created on: Dec 10, 2025
 *      Author: Khaled ElSisy
 */

#ifndef INC_DRILL_H_
#define INC_DRILL_H_

#include <stdbool.h>
#include <stdint.h>

#define DRILL_CYTRON
//#define DRILL_ROBOCLAW

// Motor's Datasheet: www.gobilda.com/5203-series-yellow-jacket-planetary-gear-motor-188-1-ratio-24mm-length-8mm-rex-shaft-30-rpm-3-3-5v-encoder/
//		Motor's planetary gear ratio	= (63/17)^4
//		Motor's Encoder input shaft PPR	= 28
//		Motor's Encoder input shaft PPR	= (63/17)^4 * 28 = 5281.1018546233881299313944995869
#define DRILL_ENCODER_PPR (5281.1018546233881299)
#ifdef DRILL_CYTRON

#define Drill_Timer &htim5
#define Drill_Auger_Channel TIM_CHANNEL_2
#define Drill_Drill_Channel TIM_CHANNEL_1
#define Drill_Auger_DIR_GPIO Auger_DIR_GPIO_Port
#define Drill_Auger_DIR_Pin Auger_DIR_Pin
#define Drill_Drill_DIR_GPIO Drill_DIR_GPIO_Port
#define Drill_Drill_DIR_Pin Drill_DIR_Pin

#endif

void Drill_Init();
void Drill_setAugerDutyCycle(int16_t dutyCycle);
void Drill_setDrillDutyCycle(int16_t dutyCycle);

#endif /* INC_DRILL_H_ */
