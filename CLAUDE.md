# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

A desktop Pomodoro timer built with Python 3.11+ and tkinter (built-in). Single-file application: `pomodoro.py`.

## Commands

```bash
python pomodoro.py          # Launch the Pomodoro timer GUI
python -c "import pomodoro" # Verify module syntax and imports
```

## Architecture

`pomodoro.py` has two classes:

- **`PomodoroTimer`** — Core state machine, UI-free. Manages phase cycle (work → short_break → long_break), countdown, pause/resume/skip/reset. Drives updates via `tkinter.after()` callbacks, not threads.
- **`PomodoroApp`** — tkinter UI layer. Instantiates `PomodoroTimer`, builds the window, and passes `_refresh` as the `on_tick` callback so the timer drives UI updates.

Constants at module level: `WORK_TIME` (25min), `SHORT_BREAK` (5min), `LONG_BREAK` (15min), `POMODOROS_PER_LONG` (4).

Color theming per phase is defined in `COLORS` dict keyed by `"work"` / `"short_break"` / `"long_break"`.
