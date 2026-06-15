#!/usr/bin/env python3
"""
focus-timer — Pomodoro CLI com estatísticas de sessão
"""
import curses
import time
import os
import sys
import json
from datetime import datetime, date

WORK_SECS = 25 * 60
BREAK_SECS = 5 * 60
LONG_BREAK_SECS = 15 * 60
STATS_FILE = os.path.join(os.path.dirname(__file__), ".focus_stats.json")

COLORS = {
    "work":  1,
    "break": 2,
    "done":  3,
    "dim":   4,
    "title": 5,
    "task":  6,
}

BAR_WIDTH = 40


def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE) as f:
            return json.load(f)
    return {"sessions": []}


def save_stats(stats):
    with open(STATS_FILE, "w") as f:
        json.dump(stats, f, indent=2)


def add_session(task, duration_secs, completed):
    stats = load_stats()
    stats["sessions"].append({
        "date": str(date.today()),
        "task": task,
        "duration_secs": duration_secs,
        "completed": completed,
    })
    save_stats(stats)


def today_summary():
    stats = load_stats()
    today = str(date.today())
    sessions = [s for s in stats["sessions"] if s["date"] == today]
    completed = [s for s in sessions if s["completed"]]
    total_min = sum(s["duration_secs"] for s in completed) // 60
    return len(completed), total_min


def init_colors():
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(COLORS["work"],  curses.COLOR_RED,    -1)
    curses.init_pair(COLORS["break"], curses.COLOR_GREEN,  -1)
    curses.init_pair(COLORS["done"],  curses.COLOR_YELLOW, -1)
    curses.init_pair(COLORS["dim"],   curses.COLOR_WHITE,  -1)
    curses.init_pair(COLORS["title"], curses.COLOR_CYAN,   -1)
    curses.init_pair(COLORS["task"],  curses.COLOR_MAGENTA,-1)


def draw_bar(stdscr, row, col, elapsed, total, color_pair):
    pct = min(elapsed / total, 1.0)
    filled = int(BAR_WIDTH * pct)
    bar = "█" * filled + "░" * (BAR_WIDTH - filled)
    stdscr.addstr(row, col, f"[{bar}]", curses.color_pair(color_pair))
    pct_str = f" {int(pct * 100):3d}%"
    stdscr.addstr(row, col + BAR_WIDTH + 2, pct_str, curses.color_pair(color_pair))


def format_time(secs):
    m, s = divmod(int(secs), 60)
    return f"{m:02d}:{s:02d}"


def beep():
    # macOS system sound
    os.system("afplay /System/Library/Sounds/Glass.aiff 2>/dev/null &")


def draw_screen(stdscr, task, phase, elapsed, total, pomodoro_num, paused):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    cx = max(0, (w - BAR_WIDTH - 10) // 2)

    color = COLORS["work"] if phase == "work" else COLORS["break"]

    # Title
    title = "🍅  FOCUS TIMER"
    stdscr.addstr(1, max(0, (w - len(title)) // 2), title,
                  curses.color_pair(COLORS["title"]) | curses.A_BOLD)

    # Tarefa
    task_label = f"▶  {task}"
    if len(task_label) > w - 4:
        task_label = task_label[:w - 7] + "..."
    stdscr.addstr(3, max(0, (w - len(task_label)) // 2), task_label,
                  curses.color_pair(COLORS["task"]) | curses.A_BOLD)

    # Fase
    phase_label = "FOCO" if phase == "work" else ("PAUSA LONGA" if total == LONG_BREAK_SECS else "PAUSA")
    pomodoro_dots = "🍅" * pomodoro_num
    stdscr.addstr(5, cx, f"{phase_label}  {pomodoro_dots}",
                  curses.color_pair(color) | curses.A_BOLD)

    # Tempo restante
    remaining = max(0, total - elapsed)
    time_str = format_time(remaining)
    stdscr.addstr(7, cx, time_str, curses.color_pair(color) | curses.A_BOLD)
    if paused:
        stdscr.addstr(7, cx + 6, "  ⏸ PAUSADO", curses.color_pair(COLORS["dim"]))

    # Barra de progresso
    draw_bar(stdscr, 9, cx, elapsed, total, color)

    # Estatísticas de hoje
    done_count, done_min = today_summary()
    stats_str = f"Hoje: {done_count} pomodoros · {done_min} min focados"
    stdscr.addstr(11, max(0, (w - len(stats_str)) // 2), stats_str,
                  curses.color_pair(COLORS["dim"]))

    # Controles
    controls = "[P] pausar   [S] pular   [Q] sair"
    stdscr.addstr(h - 2, max(0, (w - len(controls)) // 2), controls,
                  curses.color_pair(COLORS["dim"]))

    stdscr.refresh()


def run_phase(stdscr, task, phase, total, pomodoro_num):
    """Returns: 'done', 'skip', 'quit'"""
    elapsed = 0.0
    paused = False
    start = time.time()
    stdscr.nodelay(True)

    while elapsed < total:
        draw_screen(stdscr, task, phase, elapsed, total, pomodoro_num, paused)
        key = stdscr.getch()

        if key in (ord('q'), ord('Q')):
            if phase == "work":
                add_session(task, int(elapsed), completed=False)
            return "quit"
        elif key in (ord('s'), ord('S')):
            if phase == "work":
                add_session(task, int(elapsed), completed=False)
            return "skip"
        elif key in (ord('p'), ord('P')):
            paused = not paused
            if not paused:
                start = time.time() - elapsed

        if not paused:
            elapsed = time.time() - start

        time.sleep(0.1)

    if phase == "work":
        add_session(task, total, completed=True)
    beep()
    return "done"


def show_summary(stdscr, task):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    done_count, done_min = today_summary()

    lines = [
        ("🎉  SESSÃO ENCERRADA", COLORS["done"], curses.A_BOLD),
        ("", 0, 0),
        (f"Tarefa: {task}", COLORS["task"], 0),
        ("", 0, 0),
        (f"Pomodoros hoje: {done_count}", COLORS["work"], curses.A_BOLD),
        (f"Minutos focados: {done_min}", COLORS["break"], curses.A_BOLD),
        ("", 0, 0),
        ("Pressione qualquer tecla para sair.", COLORS["dim"], 0),
    ]

    start_row = max(0, (h - len(lines)) // 2)
    for i, (text, color, attr) in enumerate(lines):
        if text:
            stdscr.addstr(start_row + i,
                          max(0, (w - len(text)) // 2),
                          text,
                          curses.color_pair(color) | attr)

    stdscr.refresh()
    stdscr.nodelay(False)
    stdscr.getch()


def ask_task(stdscr):
    h, w = stdscr.getmaxyx()
    stdscr.erase()
    prompt = "Em que você vai focar hoje?"
    stdscr.addstr(h // 2 - 2, max(0, (w - len(prompt)) // 2), prompt,
                  curses.color_pair(COLORS["title"]) | curses.A_BOLD)
    hint = "(Digite e pressione Enter)"
    stdscr.addstr(h // 2 - 1, max(0, (w - len(hint)) // 2), hint,
                  curses.color_pair(COLORS["dim"]))
    input_col = max(0, (w - 40) // 2)
    stdscr.addstr(h // 2 + 1, input_col, "> ")
    curses.echo()
    curses.curs_set(1)
    stdscr.refresh()
    task = stdscr.getstr(h // 2 + 1, input_col + 2, 60).decode("utf-8").strip()
    curses.noecho()
    curses.curs_set(0)
    return task or "Sem título"


def main(stdscr):
    curses.curs_set(0)
    init_colors()

    task = ask_task(stdscr)
    pomodoro_num = 0

    while True:
        # Fase de trabalho
        pomodoro_num += 1
        result = run_phase(stdscr, task, "work", WORK_SECS, pomodoro_num)
        if result == "quit":
            break

        # Pausa — longa a cada 4 pomodoros
        if pomodoro_num % 4 == 0:
            break_total = LONG_BREAK_SECS
            break_phase = "long_break"
        else:
            break_total = BREAK_SECS
            break_phase = "break"

        result = run_phase(stdscr, task, break_phase, break_total, pomodoro_num)
        if result == "quit":
            break

    show_summary(stdscr, task)


if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
