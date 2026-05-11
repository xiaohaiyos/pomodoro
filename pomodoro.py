import tkinter as tk
import winsound

# ── 配色方案 ──────────────────────────────────────────────
COLORS = {
    "work":        {"bg": "#FFF5F5", "accent": "#E74C3C", "label": "专注工作"},
    "short_break": {"bg": "#F5FFF5", "accent": "#2ECC71", "label": "短休息"},
    "long_break":  {"bg": "#F5F8FF", "accent": "#3498DB", "label": "长休息"},
}

FONT_TIMER = ("Helvetica", 56, "bold")
FONT_LABEL = ("Microsoft YaHei", 14, "bold")
FONT_BTN   = ("Microsoft YaHei", 11)
FONT_COUNT = ("Microsoft YaHei", 10)

# ── 计时常量（秒）─────────────────────────────────────────
WORK_TIME   = 25 * 60
SHORT_BREAK =  5 * 60
LONG_BREAK  = 15 * 60
POMODOROS_PER_LONG = 4


class PomodoroTimer:
    """番茄钟核心计时逻辑，与 UI 解耦"""

    def __init__(self):
        self._tk = None
        self.reset()

    def set_tk(self, root):
        self._tk = root

    def reset(self):
        self.phase_index = 0          # 0=work, 1=short_break, 2=long_break
        self.remaining = WORK_TIME
        self.pomodoro_count = 0
        self._state = "IDLE"          # IDLE | RUNNING | PAUSED

    # ── 只读属性 ──────────────────────────────────────────
    @property
    def state(self): return self._state

    @property
    def phase(self):
        return ("work", "short_break", "long_break")[self.phase_index]

    @property
    def total_seconds(self):
        return (WORK_TIME, SHORT_BREAK, LONG_BREAK)[self.phase_index]

    # ── 控制方法 ──────────────────────────────────────────

    def start(self, on_tick):
        if self._state == "RUNNING":
            return
        if self._state == "IDLE":
            self.remaining = self.total_seconds
        self._state = "RUNNING"
        on_tick()
        self._tk.after(1000, lambda: self._tick(on_tick))

    def pause(self):
        if self._state == "RUNNING":
            self._state = "PAUSED"

    def resume(self, on_tick):
        if self._state != "PAUSED":
            return
        self._state = "RUNNING"
        self._tk.after(1000, lambda: self._tick(on_tick))

    def skip(self, on_tick):
        self._advance_phase()
        self._state = "RUNNING"
        on_tick()
        self._tk.after(1000, lambda: self._tick(on_tick))

    def reset_all(self):
        self._state = "IDLE"
        self.reset()

    # ── 内部 ──────────────────────────────────────────────

    def _tick(self, on_tick):
        """每秒回调：减一秒 → 刷新 UI → 决定下一步"""
        if self._state != "RUNNING":
            return

        self.remaining -= 1
        on_tick()

        if self.remaining <= 0:
            self.remaining = 0
            on_tick()
            try:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            except AttributeError:
                winsound.Beep(1000, 300)
            self._advance_phase()
            on_tick()  # 显示新阶段

        if self._state == "RUNNING":
            self._tk.after(1000, lambda: self._tick(on_tick))

    def _advance_phase(self):
        if self.phase == "work":
            self.pomodoro_count += 1
            self.phase_index = 2 if self.pomodoro_count % POMODOROS_PER_LONG == 0 else 1
        else:
            self.phase_index = 0
        self.remaining = self.total_seconds


# ── UI 层 ─────────────────────────────────────────────────


class PomodoroApp:
    def __init__(self):
        self.timer = PomodoroTimer()
        self.root = tk.Tk()
        self.timer.set_tk(self.root)
        self._build_ui()
        self._center_window()
        self._refresh()

    # ── 构建界面 ──────────────────────────────────────────

    def _build_ui(self):
        self.root.title("番茄钟")
        self.root.resizable(False, False)
        self.root.configure(bg="#FFFFFF")

        self.main = tk.Frame(self.root, bg="#FFFFFF")
        self.main.pack(fill="both", expand=True, padx=24, pady=20)

        # 阶段标签
        self.phase_label = tk.Label(
            self.main, font=FONT_LABEL, fg="#333", bg="#FFFFFF")

        self.phase_label.pack(pady=(0, 4))

        # 番茄计数
        self.count_label = tk.Label(
            self.main, font=FONT_COUNT, fg="#AAA", bg="#FFFFFF")
        self.count_label.pack(pady=(0, 12))

        # 倒计时数字
        self.timer_label = tk.Label(
            self.main, text="25:00", font=FONT_TIMER,
            fg="#333", bg="#FFFFFF")
        self.timer_label.pack(pady=(0, 20))

        # 进度条
        self.canvas = tk.Canvas(
            self.main, width=292, height=8,
            bg="#F0F0F0", bd=0, highlightthickness=0)
        self.canvas.pack(pady=(0, 20))

        # 按钮区
        btn_frame = tk.Frame(self.main, bg="#FFFFFF")
        btn_frame.pack()

        btn_specs = [
            ("开始",  "#E74C3C", self._on_start),
            ("暂停",  "#F39C12", self._on_pause),
            ("跳过",  "#95A5A6", self._on_skip),
            ("重置",  "#BDC3C7", self._on_reset),
        ]
        self.buttons = {}
        for text, color, cmd in btn_specs:
            key = text
            btn = tk.Button(
                btn_frame, text=text, font=FONT_BTN,
                width=7, bg=color, fg="#FFFFFF",
                activebackground=color, activeforeground="#FFFFFF",
                relief="flat", cursor="hand2", bd=0, command=cmd)
            btn.pack(side="left", padx=4)
            self.buttons[key] = btn

        # 置顶复选框
        self.top_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            self.main, text="窗口置顶", variable=self.top_var,
            command=self._on_top_toggle,
            font=FONT_COUNT, fg="#999", bg="#FFFFFF",
            activebackground="#FFFFFF", selectcolor="#FFFFFF",
        ).pack(pady=(16, 0))

    # ── 窗口居中 ──────────────────────────────────────────

    def _center_window(self):
        w, h = 340, 420
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── 刷新 UI ───────────────────────────────────────────

    def _refresh(self):
        phase = self.timer.phase
        c = COLORS[phase]
        secs = self.timer.remaining
        total = self.timer.total_seconds
        state = self.timer.state
        cnt = self.timer.pomodoro_count

        # 主题色
        self.root.configure(bg=c["bg"])
        self.main.configure(bg=c["bg"])
        self.phase_label.configure(text=c["label"], fg=c["accent"], bg=c["bg"])
        self.timer_label.configure(fg=c["accent"], bg=c["bg"])
        self.count_label.configure(fg="#BBB", bg=c["bg"])

        # 时间
        m, s = divmod(secs, 60)
        self.timer_label.configure(text=f"{m:02d}:{s:02d}")

        # 番茄计数
        icons = "🍅" * cnt if cnt <= 10 else "🍅" * 10 + "…"
        self.count_label.configure(
            text=f"已完成 {cnt} 个番茄  {icons}" if cnt else "尚未开始")

        # 进度条
        self.canvas.delete("bar")
        bar_w = int(292 * (secs / total)) if total else 0
        # 背景
        self.canvas.create_rectangle(0, 0, 292, 8,
                                     fill="#E8E8E8", outline="", tags="bar")
        # 前景
        self.canvas.create_rectangle(0, 0, bar_w, 8,
                                     fill=c["accent"], outline="", tags="bar")

        # 按钮文字 / 颜色适配状态
        start_btn = self.buttons["开始"]
        pause_btn = self.buttons["暂停"]

        start_btn.configure(bg=c["accent"],
                            activebackground=c["accent"])

        if state == "PAUSED":
            pause_btn.configure(text="继续", bg="#2ECC71",
                                activebackground="#27AE60")
        else:
            pause_btn.configure(text="暂停", bg="#F39C12",
                                activebackground="#E67E22")

    # ── 按钮事件 ──────────────────────────────────────────

    def _on_start(self):
        state = self.timer.state
        if state == "PAUSED":
            self.timer.resume(self._refresh)
        elif state == "IDLE":
            self.timer.start(self._refresh)
        self._refresh()

    def _on_pause(self):
        state = self.timer.state
        if state == "RUNNING":
            self.timer.pause()
        elif state == "PAUSED":
            self.timer.resume(self._refresh)
        self._refresh()

    def _on_skip(self):
        self.timer.skip(self._refresh)

    def _on_reset(self):
        self.timer.reset_all()
        self._refresh()

    def _on_top_toggle(self):
        self.root.attributes("-topmost", self.top_var.get())

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    PomodoroApp().run()
