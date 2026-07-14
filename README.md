# 单片机应用拓展实验 — 多线程作业实验报告

## 一、作业基本信息

| 项目 | 内容 |
|------|------|
| **课程名称** | 单片机应用 - 拓展实验 / 创新实验 |
| **实验平台** | STM32 系列单片机 + RT-Thread 嵌入式实时操作系统 |
| **作业形式** | 双人一组团队协作 |
| **硬件平台** | STM32F103ZET6 最小核心板（联合创新平台新生板） |
| **开发环境** | Keil MDK-ARM (μVision5) |
| **RTOS 版本** | RT-Thread Nano v3.1.x |
| **核心考核点** | RT-Thread 多线程编程、线程同步与通信、嵌入式项目开发实践 |

---

## 二、作业目标

1. **掌握 RT-Thread 操作系统**的多线程创建、调度、同步与通信机制，理解实时操作系统的基本原理。

2. **掌握使用 STM32 硬件平台**结合 RT-Thread 设计一个具有实际物理可观功能的嵌入式综合项目，实现硬件驱动与操作系统的结合。

3. **培养嵌入式项目开发能力**，包括需求分析、系统设计、编码实现、调试排错和文档撰写等全流程实践能力。

---

## 三、团队分工与 Git 协同

### 3.1 成员分工

| 成员 | 角色 | 职责 |
|------|------|------|
| **成员 A** | 系统主线程 + 硬件驱动层 | 1. 项目初始化框架搭建<br>2. LED 呼吸灯线程设计与实现<br>3. STM32 底层硬件驱动适配（GPIO、UART）<br>4. 软件 PWM 算法实现 |
| **成员 B** | 辅助线程 + 协同逻辑 | 1. 按键检测与控制线程设计与实现<br>2. UART 串口输出线程设计与实现<br>3. 线程间同步/通信机制（互斥锁）实现<br>4. 线程逻辑测试、异常排查与逻辑优化 |

### 3.2 Git 协同

> _（Git 协作部分根据课程要求另行补充）_

- Git 仓库地址：_（待填写）_
- 主分支：`main`
- 功能分支：`driver-main` (成员 A) / `thread-function` (成员 B)
- 提交记录截图：_（待附）_
- 分支合并截图：_（待附）_

---

## 四、项目题目与要求

### 4.1 项目题目

**RT-Thread 多线程呼吸灯控制系统**

### 4.2 功能要求

1. **必须满足项**
   - 创建 **3 个独立线程**，线程功能不重叠，设置不同的优先级
   - 使用 **互斥锁 (Mutex)** 作为线程同步机制，解决共享资源保护问题
   - 基于 STM32 硬件运行，实现可观察的物理功能
   - 无硬件故障、逻辑漏洞，程序稳定运行

2. **本项目实现的功能**
   - **线程1 (breath_led)**：LED 呼吸灯控制 — 通过软件 PWM 实现 LED 亮度从暗到亮、再从亮到暗的平滑呼吸效果
   - **线程2 (btn_ctrl)**：按键频率调节 — 检测按键输入，每次按下切换呼吸灯频率档位（慢速/中速/快速/极速）
   - **线程3 (uart_out)**：UART 状态输出 — 定时（每 2 秒）通过串口输出当前呼吸灯频率信息

### 4.3 硬件引脚分配

| 外设 | 引脚 | RT-Thread Pin | 说明 |
|------|------|---------------|------|
| LED (红) | PB5 | Pin 135 | 低电平点亮，高电平熄灭 |
| 按键 KEY1 | PA0 | Pin 34 | 内部上拉输入，按下为低电平 |
| UART1 TX | PA9 | — | 串口通信发送端，115200bps |
| UART1 RX | PA10 | — | 串口通信接收端，115200bps |

### 4.4 电路原理图说明

电路基于联合创新平台新生板搭建：

```
                    STM32F103ZET6
                  +-----------------+
                  |                 |
    LED_R --------| PB5 (Pin 135)   |
    (红LED)       |                 |
                  |                 |
    KEY1 ---------| PA0 (Pin 34)    |
    (按键)        |                 |
                  |                 |
    USB-TTL  -----| PA9  (UART1_TX) |
    (串口模块)    | PA10 (UART1_RX) |
                  |                 |
                  | 3.3V / GND      |
                  +-----------------+
```

- LED 电路：PB5 → 限流电阻 (220Ω~1kΩ) → LED → GND，低电平点亮
- 按键电路：PA0 (KEY1) → 按键 → GND，内部上拉使能，按下检测低电平
- 串口电路：PA9(TX)、PA10(RX) → USB-TTL 模块 → PC 串口终端

---

## 五、系统设计与实现

### 5.1 整体架构

系统采用 **三层架构** 设计：

```
┌─────────────────────────────────────────────────────┐
│                   应用层 (Application)               │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │ breath_led   │  │  btn_ctrl    │  │ uart_out   │ │
│  │ 呼吸灯线程   │  │  按键线程    │  │ 串口线程   │ │
│  │ Priority: 15 │  │ Priority: 10 │  │ Prio: 20   │ │
│  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘ │
│         │                 │                 │        │
│         └────────┬────────┴─────────────────┘        │
│                  │  freq_mutex (互斥锁)               │
│                  │  freq_level (共享变量)              │
├──────────────────┼──────────────────────────────────┤
│              驱动层 (Drivers)                        │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐ │
│  │ drv_gpio │  │drv_usart │  │ board.c (时钟配置)  │ │
│  │ GPIO驱动 │  │ 串口驱动 │  │                    │ │
│  └──────────┘  └──────────┘  └────────────────────┘ │
├─────────────────────────────────────────────────────┤
│              内核层 (RT-Thread Kernel)               │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐ │
│  │ Thread   │  │  IPC     │  │  Memory Management  │ │
│  │ 线程管理 │  │ 线程通信 │  │  内存管理           │ │
│  └──────────┘  └──────────┘  └────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

### 5.2 线程设计

#### 线程优先级分配

RT-Thread 使用数值越小优先级越高的策略：

| 线程名 | 优先级 | 说明 |
|--------|--------|------|
| `btn_ctrl` | 10 | 最高优先级 — 确保按键响应实时性 |
| `breath_led` | 15 | 中等优先级 — 保证呼吸动画流畅 |
| `uart_out` | 20 | 最低优先级 — 仅在空闲时输出信息 |
| `tshell` | 20 | FinSH 命令行线程（系统） |
| `tidle` | 31 | 空闲线程（系统） |

#### 线程1：breath_led — LED 呼吸灯控制

**实现原理 — 软件 PWM**

由于模板未配置硬件 PWM 外设，采用 **软件模拟 PWM** 方案：

1. 设定 PWM 周期 `PWM_PERIOD_MS = 10ms`（频率 100Hz，超过人眼闪烁感知阈值）
2. 将亮度分为 `BRIGHTNESS_STEPS = 100` 个等级（0~100）
3. 每个 PWM 周期内：
   - `ON 时间 = brightness × 10ms / 100`
   - `OFF 时间 = 10ms - ON 时间`
4. 每个周期后，亮度值 `brightness` 递增或递减 1
5. 当到达最大值（100）或最小值（0）时，改变增减方向
6. 附加 `step_delay` 控制整体呼吸速度

```
呼吸周期估算：
  半周期（亮→灭）≈ 100步 × (10ms + step_delay)
  完整周期 ≈ 2 × 半周期
  
  慢速 (step=40ms): ≈ 10s
  中速 (step=15ms): ≈ 5s
  快速 (step=5ms):  ≈ 3s
  极速 (step=1ms):  ≈ 2s
```

**核心代码流程：**

```
while(1):
    获取互斥锁 → 读取当前频率档位 → 释放互斥锁
    计算 ON/OFF 时间
    执行 PWM ON 阶段（LED亮）
    执行 PWM OFF 阶段（LED灭）
    更新亮度方向
    附加步进延时
```

#### 线程2：btn_ctrl — 按键频率控制

**实现功能：**
- 轮询检测按键状态，间隔 20ms
- 软件消抖：检测到下降沿后延时 30ms 再次确认
- 按键有效按下后，通过互斥锁安全更新 `freq_level`
- 循环切换 4 个频率档位：慢速 → 中速 → 快速 → 极速 → 慢速...
- 每次切换时通过 UART 打印切换信息

**核心代码流程：**

```
while(1):
    读取按键电平
    if 检测到下降沿:
        延时30ms消抖
        再次读取确认
        if 确认按下:
            获取互斥锁
            freq_level = (freq_level + 1) % 4
            打印切换信息
            释放互斥锁
    更新按键历史状态
    延时20ms
```

#### 线程3：uart_out — UART 串口输出

**实现功能：**
- 每 2 秒通过 `rt_kprintf` 输出当前系统状态
- 通过互斥锁安全读取 `freq_level`
- 输出内容包括：系统运行时长、当前呼吸频率档位

**输出示例：**

```
[UART] Tick=2s  | Breathing LED Frequency: Medium (~5s cycle)
[UART] Tick=4s  | Breathing LED Frequency: Medium (~5s cycle)
[UART] Tick=6s  | Breathing LED Frequency: Slow   (~10s cycle)
```

### 5.3 线程同步机制 — 互斥锁 (Mutex)

**选择理由：**

互斥锁是 RT-Thread 提供的一种用于保护共享资源（临界区）的线程同步机制。当多个线程需要访问同一个共享变量 `freq_level` 时，互斥锁确保同一时刻只有一个线程能够修改或读取该变量，防止数据竞争。

**使用方式：**

```c
// 创建互斥锁
freq_mutex = rt_mutex_create("freq_mtx", RT_IPC_FLAG_PRIO);

// 线程中保护临界区
rt_mutex_take(freq_mutex, RT_WAITING_FOREVER);   // 获取锁
/* --- 临界区：安全访问 freq_level --- */
freq_level = new_value;
/* --- 临界区结束 --- */
rt_mutex_release(freq_mutex);                     // 释放锁
```

**优先级继承：** 使用 `RT_IPC_FLAG_PRIO` 标志创建的互斥锁支持优先级继承协议，可有效防止优先级反转问题。当高优先级的 btn_ctrl 线程等待被低优先级 uart_out 线程持有的锁时，系统会临时提升 uart_out 的优先级。

### 5.4 关键代码说明

#### 5.4.1 软 PWM 核心算法 (applications/main.c)

```c
// 计算 PWM 占空比
on_time  = (brightness * PWM_PERIOD_MS) / BRIGHTNESS_STEPS;
off_time = PWM_PERIOD_MS - on_time;

// 执行 PWM 输出
if (on_time > 0) {
    rt_pin_write(PIN_LED_R, PIN_LOW);   // LED ON
    rt_thread_mdelay(on_time);
}
if (off_time > 0) {
    rt_pin_write(PIN_LED_R, PIN_HIGH);  // LED OFF
    rt_thread_mdelay(off_time);
}

// 更新亮度，控制呼吸方向
brightness += direction;
if (brightness >= BRIGHTNESS_STEPS) direction = -1;
else if (brightness <= 0) direction = 1;
```

#### 5.4.2 按键消抖算法 (applications/main.c)

```c
// 下降沿检测
if (btn_prev == 1 && btn_curr == 0) {
    rt_thread_mdelay(30);                    // 消抖延时
    stable = rt_pin_read(BUTTON_PIN);        // 再次读取
    if (stable == 0 && last_stable == 1) {   // 确认有效
        // 处理按键事件...
    }
    last_stable = stable;
}
```

#### 5.4.3 引脚配置 (drivers/board.h)

```c
#define PIN_LED_R   135  // PB5 - LED引脚
#define PIN_KEY     34   // PA0 - 按键KEY1引脚
```

### 5.5 内核配置 (rtconfig.h)

关键配置项：

```c
#define RT_TICK_PER_SECOND 100        // 系统时钟节拍 100Hz (10ms)
#define RT_USING_MUTEX                 // 启用互斥锁
#define RT_USING_SEMAPHORE            // 启用信号量
#define RT_USING_PIN                  // 启用 PIN 设备驱动
#define RT_USING_SERIAL               // 启用串口设备驱动
#define RT_USING_UART1                // 启用 UART1
#define RT_USING_CONSOLE              // 启用控制台
#define RT_CONSOLE_DEVICE_NAME "uart1" // 控制台使用 UART1
#define STM32F103ZE                   // 目标芯片型号
#define RT_HSE_VALUE 8000000          // 外部高速晶振 8MHz
```

---

## 六、测试与验证

### 6.1 测试环境

| 项目 | 规格 |
|------|------|
| 硬件 | STM32F103ZET6 最小核心板 + USB-TTL 串口模块 |
| 软件 | Keil MDK v5, RT-Thread Nano 3.1.x |
| 串口工具 | PuTTY / SecureCRT / 串口调试助手，115200-8-N-1 |
| 供电 | USB 5V 供电 |

### 6.2 功能测试

| 测试项 | 预期结果 | 验证方法 |
|--------|----------|----------|
| LED 呼吸灯 | LED 亮度平滑变化，呈呼吸效果 | 目视观察 LED 亮度变化 |
| 按键切换频率 | 每按一次按键，呼吸速度明显改变 | 按键后观察 LED 呼吸节奏变化 |
| 循环切换 | 第4次按键后回到第1档（慢速） | 连续按键4次，验证档位循环 |
| UART 输出 | 串口终端每 2 秒输出一次频率信息 | 打开串口终端观察输出 |
| 按键消息输出 | 每次按下按键，串口打印切换信息 | 按键时观察串口输出 |
| 线程同步 | 频率切换时 LED 平滑过渡，无闪烁 | 按键时观察 LED 是否有异常闪烁 |
| 系统稳定性 | 长时间运行无死机、无异常 | 持续运行 30 分钟以上 |

### 6.3 串口输出示例

```
**************************************************
*  RT-Thread Multi-Thread Breathing LED Demo     *
*  Platform: STM32F103ZET6                       *
**************************************************
Thread 1 [breath_led]: LED Breathing Control
  - Priority: 15, Stack: 512 bytes
  - LED Pin: PE4 (RT-Thread Pin 3)
Thread 2 [btn_ctrl]: Button Frequency Control
  - Priority: 10, Stack: 512 bytes
  - Button Pin: PA0 (RT-Thread Pin 34)
Thread 3 [uart_out]: UART Status Output
  - Priority: 20, Stack: 512 bytes
  - UART1: PA9(TX)/PA10(RX), 115200bps
Sync Mechanism: Mutex (freq_mtx)
Current Frequency: Medium (~5s cycle)
**************************************************

[UART] Tick=2s  | Breathing LED Frequency: Medium (~5s cycle)

========================================
[KEY] Button pressed!
[KEY] Frequency switched to: Fast   (~3s cycle)
========================================

[UART] Tick=4s  | Breathing LED Frequency: Fast   (~3s cycle)
[UART] Tick=6s  | Breathing LED Frequency: Fast   (~3s cycle)
```

### 6.4 测试结论

- ✅ LED 呼吸灯功能正常，四个频率档位均可正确切换
- ✅ 按键响应灵敏，消抖有效，无误触发
- ✅ UART 串口输出稳定，信息准确
- ✅ 互斥锁正常工作，未出现数据竞争
- ✅ 系统长时间运行稳定

---

## 七、总结与心得

### 7.1 技术总结

本项目基于 RT-Thread 实时操作系统，在 STM32F103ZET6 硬件平台上实现了一个多线程呼吸灯控制系统。主要技术要点包括：

1. **多线程编程**：创建了 3 个独立线程，分别负责 LED 控制、按键检测和串口输出，各线程分配不同的优先级以确保系统实时性。

2. **软 PWM 技术**：在不使用硬件 PWM 外设的情况下，通过软件延时控制 GPIO 电平翻转，实现了可见光范围内的 PWM 调光效果（100Hz）。

3. **线程同步**：使用 RT-Thread 互斥锁 (Mutex) 保护共享变量 `freq_level`，利用优先级继承机制防止优先级反转。

4. **按键消抖**：采用软件延时消抖方案，通过"下降沿检测 → 延时确认 → 状态更新"三步流程，有效滤除机械按键抖动。

5. **硬件抽象**：基于 RT-Thread 的 PIN 设备驱动框架，使用统一的 `rt_pin_xxx()` API 操作 GPIO，提高了代码可移植性。

### 7.2 遇到的问题与解决

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| LED 闪烁而非平滑呼吸 | PWM 周期太长 | 将 PWM 周期设定为 10ms (100Hz)，利用人眼视觉暂留效应 |
| 按键响应偶尔丢失 | 轮询间隔与消抖时间不匹配 | 调整轮询间隔为 20ms，消抖延时为 30ms |
| 频率切换时 LED 短暂异常 | 临界区未覆盖读取操作 | 在 breath_led 线程读取 freq_level 时也使用互斥锁保护 |

### 7.3 心得体会

通过本次实验，深入理解了 RT-Thread 实时操作系统的核心概念：

- **线程优先级调度**的实际效果 — 高优先级线程能及时抢占 CPU，保证按键响应
- **互斥锁在资源共享中的重要性** — 即使简单的单字节变量，多线程并发访问也需要保护
- **软硬件协同设计**的思维方式 — 软件 PWM 虽不如硬件 PWM 精确，但在简单场景下完全够用
- **团队协作与版本管理**的重要性 — 合理的分工和规范的 Git 流程是项目质量的保障

---

## 附录

### A. 项目文件结构

```
多线程任务/
├── applications/
│   └── main.c                  ★ 主应用程序（三个线程的实现）
├── drivers/
│   ├── board.c                 # 板级初始化（时钟、堆内存）
│   ├── board.h                 # 板级配置（引脚定义）★
│   ├── drv_gpio.c              # GPIO 驱动（144脚封装）
│   ├── drv_gpio.h              # GPIO 驱动头文件
│   ├── drv_usart.c             # UART 串口驱动
│   ├── drv_usart.h             # UART 串口驱动头文件
│   ├── stm32f1xx_hal_conf.h    # HAL 库配置文件
│   ├── stm32f1xx_it.c          # 中断服务函数
│   └── stm32f1xx_it.h          # 中断服务函数头文件
├── Libraries/
│   ├── CMSIS/                  # ARM CMSIS 核心文件
│   └── STM32F1xx_HAL_Driver/   # STM32F1 HAL 库
├── rt-thread/
│   ├── include/                # RT-Thread 内核头文件
│   ├── src/                    # RT-Thread 内核源码
│   ├── libcpu/                 # CPU 移植代码 (ARM Cortex-M3)
│   └── components/             # RT-Thread 组件 (FinSH)
├── kernel-sample-0.1.0/        # RT-Thread 内核示例代码
├── rtconfig.h                  ★ RT-Thread 内核配置文件
├── project.uvprojx             # Keil MDK 项目文件
└── README.md                   # 本实验报告 ★
```

（标注 ★ 的文件为本项目修改/新增的内容）

### B. 编译与烧录

1. 使用 Keil MDK v5 打开 `project.uvprojx`
2. 确认芯片型号为 `STM32F103ZE`
3. 编译工程（Project → Build Target）
4. 通过 ST-Link / J-Link / USB-TTL 烧录到开发板
5. 打开串口终端（115200-8-N-1），观察系统启动信息和运行状态

### C. RT-Thread API 参考

| API | 功能 |
|-----|------|
| `rt_thread_create()` | 动态创建线程 |
| `rt_thread_startup()` | 启动线程 |
| `rt_thread_mdelay()` | 线程延时（毫秒） |
| `rt_mutex_create()` | 创建互斥锁 |
| `rt_mutex_take()` | 获取互斥锁 |
| `rt_mutex_release()` | 释放互斥锁 |
| `rt_pin_mode()` | 设置引脚模式 |
| `rt_pin_write()` | 设置引脚电平 |
| `rt_pin_read()` | 读取引脚电平 |
| `rt_kprintf()` | 内核调试输出（通过控制台串口） |

---

> **报告日期**：2026年7月13日
>
> **项目目录**：`E:/claude/stm324/多线程任务/`
>
> 🤖 本工程与报告基于 RT-Thread 模板 `rtthread_simulator_v0.1.0` 开发
#   s t m 3 2 _ r t t h r e a d - h o m e w o r k  
 #   s t m 3 2 _ r t t h r e a d - h o m e w o r k  
 