/**
 * @file    app_main.c
 * @brief   Application Layer Initialization Implementation.
 */

#include "app_main.h"
#include "app_tasks.h"
#include "microros.h"

#include "FreeRTOS.h"
#include "task.h"

/* ============================================================================
 * Public Function Implementations
 * ============================================================================ */

void App_Main_Init(void)
{
    /* 1. Initialize micro-ROS task (node entity, transport layer, & agent connection) */
    App_microROS_Task_Create();

    /* 2. Instantiate high-level rover control and telemetry FreeRTOS tasks */
    App_Tasks_Create();
}
