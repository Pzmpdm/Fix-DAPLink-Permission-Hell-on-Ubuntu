# talos_shell.py

import os
import subprocess
import msvcrt
import signal

# -----------------------------
# 任务注册表
# -----------------------------
TASKS = [
    ("功能1：单目测距", "distance.py"),
    ("功能2：标靶对正", "align.py"),
    ("功能3：调出测距结果", "3.py"),
    ("功能4：擦除整个Flash", "4.py"),
    ("退出 Talos", None)

]

current_process = None


# -----------------------------
# 清屏
# -----------------------------
def clear():
    os.system("cls")


# -----------------------------
# 绘制菜单
# -----------------------------
def draw_menu(index):

    # 光标移动到左上角
    print("\033[H", end="")

    print("Talos\n")

    for i, task in enumerate(TASKS):

        if i == index:
            print(f"> ({i+1}) {task[0]}")
        else:
            print(f"  ({i+1}) {task[0]}")


# -----------------------------
# 读取键盘
# -----------------------------
def get_key():

    key = msvcrt.getch()

    # 方向键
    if key == b'\xe0':
        key = msvcrt.getch()

        if key == b'H':
            return "UP"

        if key == b'P':
            return "DOWN"

    # 回车
    if key == b'\r':
        return "ENTER"

    return None


# -----------------------------
# 菜单选择
# -----------------------------
def menu():

    clear()

    index = 0

    while True:

        draw_menu(index)

        key = get_key()

        if key == "UP":
            index = (index - 1) % len(TASKS)

        elif key == "DOWN":
            index = (index + 1) % len(TASKS)

        elif key == "ENTER":
            return index


# -----------------------------
# Ctrl+C 信号处理
# -----------------------------
def signal_handler(sig, frame):

    global current_process

    if current_process and current_process.poll() is None:

        print("\n[ Talos ] 正在终止任务...")
        current_process.kill()
        current_process = None


signal.signal(signal.SIGINT, signal_handler)


# -----------------------------
# 运行任务
# -----------------------------
def run_task(index):

    global current_process

    name, file = TASKS[index]

    clear()

    print(f"[ Talos ] 启动任务: {name}")
    print("[ Talos ] Ctrl+C 可终止任务\n")

    try:

        current_process = subprocess.Popen(
            ["python", file]
        )

        current_process.wait()

    except KeyboardInterrupt:

        if current_process:
            current_process.kill()

    finally:

        current_process = None
        print("\n[ Talos ] 返回菜单...")
        input("按 Enter 继续...")


# -----------------------------
# 主循环
# -----------------------------
def main():

    clear()

    while True:

        index = menu()

        # 如果是退出选项
        if TASKS[index][1] is None:
            clear()
            print("Talos Shell 已退出")
            break

        run_task(index)

if __name__ == "__main__":
    main()
