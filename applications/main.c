/*
 * File      : main.c
 * This file is part of RT-Thread RTOS
 * COPYRIGHT (C) 2006 - 2018, RT-Thread Development Team
 *
 *  This program is free software; you can redistribute it and/or modify
 *  it under the terms of the GNU General Public License as published by
 *  the Free Software Foundation; either version 2 of the License, or
 *  (at your option) any later version.
 *
 *  This program is distributed in the hope that it will be useful,
 *  but WITHOUT ANY WARRANTY; without even the implied warranty of
 *  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *  GNU General Public License for more details.
 *
 * Change Logs:
 * Date           Author       Notes
 * 2026-07-13     Student      Multi-thread breathing LED with button & UART
 *
 * 功能说明：
 * 本程序基于 RT-Thread 实时操作系统，创建了三个独立线程：
 *   线程1 (breath_led):    LED 呼吸灯控制，实现 PWM 调光呼吸效果
 *   线程2 (btn_ctrl):       按键检测与控制，切换呼吸灯频率档位
 *   线程3 (uart_out):       UART 串口输出，定时打印当前呼吸灯频率
 *
 * 同步机制：使用互斥锁 (mutex) 保护共享变量 freq_level，
 *          确保多线程访问共享数据的安全性。
 *
 * 硬件平台：STM32F103ZET6 最小核心板
 *   LED:    PB5 (RT-Thread Pin 135) — 低电平点亮
 *   按键:   PA0 (RT-Thread Pin 34) — KEY1，内部上拉输入
 *   UART1:  PA9(TX) / PA10(RX) — 控制台输出，波特率 115200
 */

#include <rthw.h>
#include <rtthread.h>
#include <rtdevice.h>
#include <stdio.h>
#include <board.h>

/*===========================================================================
 * 线程配置宏定义
 *===========================================================================*/
/* 线程优先级 — 数值越小优先级越高
 * btn_ctrl 优先级最高，保证按键响应及时
 * breath_led 优先级中等，保证呼吸效果流畅
 * uart_out 优先级最低，仅定时输出信息
 */

/* 按键引脚定义 (PA0 = KEY1, RT-Thread Pin 34, 144脚封装) */
#define BUTTON_PIN              34

/*===========================================================================
 * 呼吸灯频率档位定义
 *===========================================================================*/
/* 呼吸频率档位 — step_delay 表示每个亮度步进之间附加的延时(ms)
 * 值越大呼吸越慢，值越小呼吸越快
 * 一个完整呼吸周期 ≈ 100步 × (PWM_PERIOD_MS + step_delay) × 2(明+暗)
 */
#define FREQ_SLOW               40    /* 慢速呼吸：约 10s 完整周期 */
#define FREQ_MEDIUM             15    /* 中速呼吸：约 5s 完整周期  */
#define FREQ_FAST               5     /* 快速呼吸：约 3s 完整周期  */
#define FREQ_FASTER             1     /* 极速呼吸：约 2s 完整周期  */

#define FREQ_LEVEL_COUNT        4     /* 频率档位数量 */

/* 软 PWM 参数 */
#define PWM_PERIOD_MS           10    /* PWM 周期 10ms (=100Hz，无闪烁) */
#define BRIGHTNESS_STEPS        100   /* 亮度等级数 (0~100) */

/*===========================================================================
 * 全局共享数据（受互斥锁保护）
 *===========================================================================*/
/* 频率档位查找表 */
/*===========================================================================
 * 线程1: LED 呼吸灯控制线程
 *
 * 功能：通过软件 PWM 实现 LED 呼吸灯效果。
 *       亮度从 0 逐渐增加到最大，再逐渐减小到 0，循环往复。
 *       呼吸速度由全局变量 freq_level 控制。
 *
 * 软 PWM 原理：
 *   将每个 PWM 周期分为 ON 和 OFF 两段：
 *     ON  时间 = brightness / BRIGHTNESS_STEPS * PWM_PERIOD_MS
 *     OFF 时间 = PWM_PERIOD_MS - ON 时间
 *   brightness 在 0~100 之间来回变化，形成呼吸效果。
 *===========================================================================*/
/*======================================================================
 * 主函数
 *
 * 初始化互斥锁、创建并启动三个应用线程。
 *===========================================================================*/
int main(void)
{
    rt_base_t level;

    /* 关闭全局中断，防止线程在初始化完成前被调度 */
    level = rt_hw_interrupt_disable();

    /* ---- 1. 创建互斥锁 ---- */
    freq_mutex = rt_mutex_create("freq_mtx", RT_IPC_FLAG_PRIO);
    if (freq_mutex == RT_NULL)
    {
        rt_kprintf("ERROR: Failed to create mutex!\n");
        return -1;
    }


    /* ---- 5. 打印系统启动信息 ---- */
    rt_kprintf("\n");
    rt_kprintf("**************************************************\n");
    rt_kprintf("*  RT-Thread Multi-Thread Breathing LED Demo     *\n");
    rt_kprintf("*  Platform: STM32F103ZET6                       *\n");
    rt_kprintf("**************************************************\n");
    rt_kprintf("Thread 1 [breath_led]: LED Breathing Control\n");
    rt_kprintf("  - Priority: %d, Stack: %d bytes\n",
               THREAD_LED_PRIORITY, THREAD_STACK_SIZE);
    rt_kprintf("  - LED Pin: PB5 (RT-Thread Pin %d)\n", PIN_LED_R);
    rt_kprintf("Thread 2 [btn_ctrl]: Button Frequency Control\n");
    rt_kprintf("  - Priority: %d, Stack: %d bytes\n",
               THREAD_BTN_PRIORITY, THREAD_STACK_SIZE);
    rt_kprintf("  - Button Pin: PA0 (RT-Thread Pin %d)\n", BUTTON_PIN);
    rt_kprintf("Thread 3 [uart_out]: UART Status Output\n");
    rt_kprintf("  - Priority: %d, Stack: %d bytes\n",
               THREAD_UART_PRIORITY, THREAD_STACK_SIZE);
    rt_kprintf("  - UART1: PA9(TX)/PA10(RX), 115200bps\n");
    rt_kprintf("Sync Mechanism: Mutex (freq_mtx)\n");
    rt_kprintf("Current Frequency: %s\n", freq_names[freq_level]);
    rt_kprintf("**************************************************\n\n");

    /* ---- 6. 恢复中断，开始多线程调度 ---- */
    rt_hw_interrupt_enable(level);

    return 0;
}
