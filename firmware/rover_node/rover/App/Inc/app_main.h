/**
 * @file    app_main.h
 * @brief   Application Layer Entry Point Header.
 * @note    HANDOFF NOTE FOR FUTURE TEAMS:
 *          App_Main_Init() serves as the bridge between STM32 HAL/Core initialization
 *          in main.c and the RTOS / micro-ROS task execution threads.
 *          Call this function inside main.c right before vTaskStartScheduler().
 */

#ifndef ROVER_APP_INC_APP_MAIN_H_
#define ROVER_APP_INC_APP_MAIN_H_

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * Public Function Prototypes
 * ============================================================================ */

/**
 * @brief  Initializes the top-level application tasks and micro-ROS communications layer.
 * @note   This function should be called after hardware HAL peripherals and RTOS-dependent
 *         primitives (queues, mutexes, semaphores) are instantiated, prior to starting the scheduler.
 */
void App_Main_Init(void);

#ifdef __cplusplus
}
#endif

#endif /* ROVER_APP_INC_APP_MAIN_H_ */
