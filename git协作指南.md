# Git 团队协作指南

结合你们当前的 STM32 嵌入式项目场景，以下是 Git 团队协作的完整流程。

---

## 一、基础概念

| 概念 | 说明 |
|------|------|
| **仓库 (Repo)** | 项目的存储位置，包含所有代码和历史记录 |
| **远程仓库 (Remote)** | 托管在服务器上的仓库（GitHub/Gitee/GitLab） |
| **分支 (Branch)** | 独立的开发线，互不影响 |
| **克隆 (Clone)** | 将远程仓库下载到本地 |
| **提交 (Commit)** | 保存一次代码快照 |
| **推送 (Push)** | 将本地提交上传到远程 |
| **拉取 (Pull)** | 从远程下载最新代码 |
| **合并 (Merge)** | 将一个分支的改动合并到另一个分支 |
| **冲突 (Conflict)** | 两个人修改了同一行代码，需要手动解决 |

---

## 二、推荐工作流：Feature Branch（功能分支）

这是最适合你们两人小组的模式：

```
main (主分支，只放稳定代码)
  │
  ├── driver-main (成员A：系统主线程 + 硬件驱动)
  │
  └── thread-function (成员B：辅助线程 + 协同逻辑)
```

### 核心原则

> **永远不要在 main 分支上直接写代码。所有开发都在功能分支上进行，完成后合并回 main。**

---

## 三、完整操作步骤

### 第 1 步：一个人创建远程仓库

在 GitHub / Gitee 上创建仓库，例如命名为 `stm32-multithread`，**不要**勾选 "Initialize with README"（你们已有代码）。

### 第 2 步：将本地项目推送到远程

```bash
# 在项目根目录初始化 Git
cd "E:\claude\stm324\多线程任务"
git init

# 创建 .gitignore 文件（排除编译产物）
cat > .gitignore << 'EOF'
# Keil MDK 编译产物
*.lst
*.obj
*.htm
*.axf
*.hex
*.bin
*.map
*.build_log.htm
*.dep
JLinkLog.txt

# 编辑器临时文件
*.uvguix.*
*.scvd
EOF

# 添加所有文件并提交
git add .
git commit -m "初始提交：RT-Thread 多线程呼吸灯项目"

# 关联远程仓库
git remote add origin <你的仓库地址>

# 推送到远程
git push -u origin main
```

### 第 3 步：另一位成员克隆仓库

```bash
git clone <仓库地址>
cd stm32-multithread
```

---

## 四、日常工作流程

### 成员 A 的工作流（以 `driver-main` 分支为例）

```bash
# 1. 切换到 main，拉取最新代码
git checkout main
git pull origin main

# 2. 创建自己的功能分支（如果还没创建）
git checkout -b driver-main

# 3. 在新分支上开发...（写代码、调试）

# 4. 查看修改了哪些文件
git status

# 5. 添加修改并提交
git add applications/main.c drivers/board.h
git commit -m "添加 LED 呼吸灯线程和 GPIO 驱动"

# 6. 推送到远程（首次推送需要 set-upstream）
git push -u origin driver-main

# 7. 后续推送直接用
git push
```

### 成员 B 的工作流（以 `thread-function` 分支为例）

```bash
git checkout main
git pull origin main
git checkout -b thread-function

# 开发按键检测和 UART 线程...
git add .
git commit -m "实现按键检测线程和 UART 串口输出"
git push -u origin thread-function
```

---

## 五、合并代码（重要！）

当一个功能开发完成，需要合并到 `main`：

### 方式一：Pull Request（推荐，适合 GitHub/Gitee）

```bash
# 1. 确保分支代码已全部推送
git push origin driver-main

# 2. 打开 GitHub/Gitee 网页
#    找到你的仓库 → Pull Requests → New Pull Request
#    选择 base: main  ← compare: driver-main

# 3. 队友 Review 代码后，点击 Merge

# 4. 合并后，本地切回 main 拉取最新
git checkout main
git pull origin main
```

### 方式二：本地合并（简单直接）

```bash
# 1. 确保当前分支已提交
git checkout driver-main
git add .
git commit -m "完成驱动层开发"
git push

# 2. 切回 main，拉取最新
git checkout main
git pull origin main

# 3. 合并功能分支
git merge driver-main

# 4. 推送到远程
git push origin main

# 5. （可选）删除已合并的功能分支
git branch -d driver-main
git push origin --delete driver-main
```

---

## 六、解决冲突

当两人修改了同一个文件，合并时会发生冲突：

```bash
# 合并时出现冲突提示
$ git merge thread-function
Auto-merging applications/main.c
CONFLICT (content): Merge conflict in applications/main.c
Automatic merge failed; fix conflicts and then commit the result.
```

### 解决步骤

**1. 打开冲突文件**，会看到类似标记：

```c
void rt_application_init(void)
{
<<<<<<< HEAD
    // 成员A 的代码
    breath_led_thread_init();
=======
    // 成员B 的代码
    btn_ctrl_thread_init();
    uart_out_thread_init();
>>>>>>> thread-function
}
```

**2. 手动编辑**，保留需要的代码，删除标记：

```c
void rt_application_init(void)
{
    breath_led_thread_init();
    btn_ctrl_thread_init();
    uart_out_thread_init();
}
```

**3. 标记冲突已解决并提交：**

```bash
git add applications/main.c
git commit -m "合并 thread-function 分支，解决 main.c 冲突"
git push
```

---

## 七、日常 Git 命令速查

```bash
git status                  # 查看当前状态
git log --oneline --graph   # 查看提交历史图
git diff                    # 查看具体改了什么
git diff --staged           # 查看已暂存的改动
git stash                   # 暂存当前改动（临时切分支用）
git stash pop               # 恢复暂存的改动
git checkout -- <file>      # 放弃某个文件的修改
git reset --soft HEAD~1     # 撤销最近一次 commit（保留修改）
git branch -a               # 查看所有分支（含远程）
```

---

## 八、针对你们项目的建议

根据你们 README 中的分工，建议的 Git 协作流程：

| 阶段 | 成员 A (`driver-main`) | 成员 B (`thread-function`) |
|------|------------------------|---------------------------|
| 1 | 搭建项目框架，提交 `board.h/c` | — |
| 2 | 实现 `breath_led` 线程 | 同时实现 `btn_ctrl` 线程 |
| 3 | 完成 GPIO 驱动 | 同时实现 `uart_out` 线程 |
| 4 | 提交 PR → 队友 Review | 提交 PR → 队友 Review |
| 5 | 合并到 main，测试集成 | 合并到 main，测试集成 |

这样两人可以**并行开发**，互不干扰，最后通过 PR/Merge 集成在一起。

---

> **一句话总结**：各自在分支上开发 → 提交 → 推送到远程 → 创建 Pull Request → 队友 Review → 合并到 main → 拉取最新代码 → 继续下一轮开发。
