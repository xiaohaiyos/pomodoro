import tkinter as tk
import winsound

# ── 配色：暗色主题 ────────────────────────────────────────
BG_DARK     = "#0F0F1A"
TEXT        = "#EEEEF0"
TEXT_DIM    = "#8888A0"
RING_TRACK  = "#252545"
BTN_BG      = "#2A2A45"
BTN_ACTIVE  = "#3D3D65"

PHASE_COLORS = {
    "work":        "#FF6B6B",
    "short_break": "#4ECDC4",
    "long_break":  "#A78BFA",
}
PHASE_LABELS = {
    "work":        "专注工作",
    "short_break": "短休息",
    "long_break":  "长休息",
}

# ── 计时常量 ──────────────────────────────────────────────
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
        self.phase_index = 0
        self.remaining = WORK_TIME
        self.pomodoro_count = 0
        self._state = "IDLE"

    @property
    def state(self): return self._state

    @property
    def phase(self):
        return ("work", "short_break", "long_break")[self.phase_index]

    @property
    def total_seconds(self):
        return (WORK_TIME, SHORT_BREAK, LONG_BREAK)[self.phase_index]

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

    def _tick(self, on_tick):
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
            on_tick()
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
        self._prev_state = "IDLE"
        self._build_ui()
        self._center_window()
        self._refresh()

    def _build_ui(self):
        self.root.title("番茄钟")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_DARK)

        self.main = tk.Frame(self.root, bg=BG_DARK)
        self.main.pack(fill="both", expand=True, padx=28, pady=24)

        # ── 阶段标签 ──
        self.phase_label = tk.Label(
            self.main, text="", font=("Microsoft YaHei", 13, "bold"),
            fg=TEXT, bg=BG_DARK)
        self.phase_label.pack(pady=(0, 4))

        # ── 番茄计数 ──
        self.count_label = tk.Label(
            self.main, text="", font=("Microsoft YaHei", 9),
            fg=TEXT_DIM, bg=BG_DARK)
        self.count_label.pack(pady=(0, 20))

        # ── 环形进度 Canvas ──
        ring_size = 260
        self.ring_canvas = tk.Canvas(
            self.main, width=ring_size, height=ring_size,
            bg=BG_DARK, bd=0, highlightthickness=0)
        self.ring_canvas.pack()

        self._ring_cx = ring_size // 2
        self._ring_cy = ring_size // 2
        self._ring_r  = 108
        self._ring_sw = 11

        # 背景轨道
        r = self._ring_r
        bb = (self._ring_cx - r, self._ring_cy - r,
              self._ring_cx + r, self._ring_cy + r)
        self.ring_canvas.create_arc(*bb, start=90, extent=-359.99,
                                     style='arc', width=self._ring_sw,
                                     outline=RING_TRACK, tags="track")

        # ── 计时器文字（叠加在环上）──
        self.timer_label = tk.Label(
            self.main, text="25:00",
            font=("Helvetica", 42, "bold"),
            fg=TEXT, bg=BG_DARK)
        self.timer_label.place(in_=self.ring_canvas, relx=0.5, rely=0.44,
                                anchor="center")

        # ── 暂停指示 ──
        self.pause_label = tk.Label(
            self.main, text="⏸  已暂停", font=("Microsoft YaHei", 10),
            fg=TEXT_DIM, bg=BG_DARK)

        # ── 按钮区 ──
        btn_frame = tk.Frame(self.main, bg=BG_DARK)
        btn_frame.pack(pady=(24, 0))

        btn_specs = [
            ("开始", self._on_start),
            ("暂停", self._on_pause),
            ("跳过", self._on_skip),
            ("重置", self._on_reset),
        ]
        self.buttons = {}
        for text, cmd in btn_specs:
            btn = tk.Button(
                btn_frame, text=text, font=("Microsoft YaHei", 11),
                width=6, bg=BTN_BG, fg=TEXT,
                activebackground=BTN_ACTIVE, activeforeground=TEXT,
                relief="flat", cursor="hand2", bd=0,
                highlightthickness=0, padx=8, pady=4,
                command=cmd)
            btn.pack(side="left", padx=5)
            self.buttons[text] = btn

        # ── 置顶 ──
        self.top_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            self.main, text="窗口置顶", variable=self.top_var,
            command=self._on_top_toggle,
            fg=TEXT_DIM, bg=BG_DARK,
            activebackground=BG_DARK, activeforeground=TEXT,
            selectcolor=BG_DARK,
            font=("Microsoft YaHei", 9),
            bd=0, highlightthickness=0,
        ).pack(pady=(20, 0))

    def _center_window(self):
        w, h = 380, 520
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── 刷新 UI ───────────────────────────────────────────

    def _refresh(self):
        phase = self.timer.phase
        accent = PHASE_COLORS[phase]
        label = PHASE_LABELS[phase]
        secs = self.timer.remaining
        total = self.timer.total_seconds
        state = self.timer.state
        cnt = self.timer.pomodoro_count
        ratio = secs / total if total else 0

        # 阶段标签
        self.phase_label.configure(text=f"●  {label}", fg=accent)

        # 番茄计数
        icons = "🍅" * min(cnt, 12)
        self.count_label.configure(
            text=f"已完成 {cnt} 个番茄  {icons}" if cnt else "准备开始")

        # 计时器
        m, s = divmod(secs, 60)
        self.timer_label.configure(text=f"{m:02d}:{s:02d}", fg=accent)

        # 进度环
        self.ring_canvas.delete("progress")
        r = self._ring_r
        cx, cy = self._ring_cx, self._ring_cy
        bb = (cx - r, cy - r, cx + r, cy + r)

        if state == "IDLE":
            ring_color = RING_TRACK
            extent_val = -359.99
        else:
            ring_color = accent
            extent_val = -359.99 * max(ratio, 0.003)

        self.ring_canvas.create_arc(*bb, start=90, extent=extent_val,
                                     style='arc', width=self._ring_sw,
                                     outline=ring_color, tags="progress")

        # 暂停指示
        if state == "PAUSED":
            self.pause_label.place(in_=self.ring_canvas,
                                    relx=0.5, rely=0.78, anchor="center")
        else:
            self.pause_label.place_forget()

        # 只在状态变化时更新按钮
        if state != self._prev_state:
            self._update_buttons(state)
            self._prev_state = state

    def _update_buttons(self, state):
        """状态切换时更新按钮样式"""
        pause_btn = self.buttons["暂停"]
        if state == "PAUSED":
            pause_btn.configure(text="继续", bg="#48BB78",
                                activebackground="#3DA868")
        else:
            pause_btn.configure(text="暂停", bg=BTN_BG,
                                activebackground=BTN_ACTIVE)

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
