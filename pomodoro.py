#!/usr/bin/env python3
"""Terminal Pomodoro Timer with ASCII progress bar and session stats."""

import time
import sys
import os
import json
import signal
from datetime import datetime, date
from pathlib import Path

STATS_FILE = Path.home() / ".pomodoro_stats.json"

WORK_MIN = 25
SHORT_BREAK_MIN = 5
LONG_BREAK_MIN = 15
POMODOROS_BEFORE_LONG = 4

# Colors
RED    = "\033[91m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
WHITE  = "\033[97m"
GRAY   = "\033[90m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def clear():
    os.system("clear")

def load_stats():
    if STATS_FILE.exists():
        with open(STATS_FILE) as f:
            return json.load(f)
    return {"sessions": [], "total_pomodoros": 0}

def save_stats(stats):
    with open(STATS_FILE, "w") as f:
        json.dump(stats, f, indent=2)

def add_pomodoro(stats):
    today = str(date.today())
    stats["total_pomodoros"] += 1
    stats["sessions"].append({"date": today, "completed_at": datetime.now().isoformat()})
    stats["sessions"] = stats["sessions"][-100:]  # keep last 100
    save_stats(stats)

def today_count(stats):
    today = str(date.today())
    return sum(1 for s in stats["sessions"] if s["date"] == today)

def progress_bar(elapsed, total, width=40):
    ratio = elapsed / total
    filled = int(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    pct = int(ratio * 100)
    return bar, pct

def tomato(n):
    return "🍅" * n + "○" * (POMODOROS_BEFORE_LONG - n % POMODOROS_BEFORE_LONG - 1) if n % POMODOROS_BEFORE_LONG != 0 else "🍅" * POMODOROS_BEFORE_LONG

def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"

def run_timer(label, color, duration_min, stats, pomodoro_count):
    duration = duration_min * 60
    start = time.time()

    def handle_sigint(sig, frame):
        print(f"\n\n{GRAY}タイマーを中断しました。{RESET}")
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sigint)

    while True:
        elapsed = time.time() - start
        if elapsed >= duration:
            elapsed = duration

        bar, pct = progress_bar(elapsed, duration)
        remaining = duration - elapsed

        clear()
        print()
        print(f"  {BOLD}{color}{'='*50}{RESET}")
        print(f"  {BOLD}{color}  {label}{RESET}")
        print(f"  {BOLD}{color}{'='*50}{RESET}")
        print()
        print(f"  {WHITE}残り時間  {BOLD}{format_time(remaining)}{RESET}  /  {format_time(duration)}")
        print()
        print(f"  {color}[{bar}]{RESET} {WHITE}{pct}%{RESET}")
        print()

        today = today_count(stats)
        total = stats["total_pomodoros"]
        print(f"  {GRAY}今日: {WHITE}{today}{GRAY} 🍅  |  累計: {WHITE}{total}{GRAY} 🍅{RESET}")
        print()
        print(f"  {GRAY}Ctrl+C で中断{RESET}")

        if elapsed >= duration:
            break

        time.sleep(0.5)

    bell()
    return True

def bell():
    print("\a", end="", flush=True)

def show_stats(stats):
    clear()
    print()
    print(f"  {BOLD}{CYAN}📊 ポモドーロ統計{RESET}")
    print(f"  {'─'*30}")
    today = today_count(stats)
    total = stats["total_pomodoros"]
    print(f"  今日の完了数  : {BOLD}{today}{RESET} 🍅")
    print(f"  累計完了数    : {BOLD}{total}{RESET} 🍅")
    if total > 0:
        print(f"  総作業時間    : {BOLD}{total * WORK_MIN}{RESET} 分")

    # last 7 days
    from collections import Counter
    recent = Counter(s["date"] for s in stats["sessions"][-50:])
    if recent:
        print()
        print(f"  {GRAY}直近の記録:{RESET}")
        for d in sorted(recent)[-5:]:
            bar = "🍅" * recent[d]
            print(f"  {GRAY}{d}{RESET}  {bar}")
    print()
    input(f"  {GRAY}Enter で戻る{RESET}")

def menu(pomodoro_count, stats):
    clear()
    print()
    print(f"  {BOLD}{RED}🍅 ポモドーロタイマー{RESET}")
    print(f"  {'─'*30}")
    print()

    next_is_long = (pomodoro_count > 0 and pomodoro_count % POMODOROS_BEFORE_LONG == 0)
    break_label = f"長い休憩 ({LONG_BREAK_MIN}分)" if next_is_long else f"短い休憩 ({SHORT_BREAK_MIN}分)"

    print(f"  {GREEN}[1]{RESET} 作業開始 ({WORK_MIN}分)")
    print(f"  {CYAN}[2]{RESET} {break_label}")
    print(f"  {YELLOW}[3]{RESET} 統計を見る")
    print(f"  {GRAY}[4]{RESET} 終了")
    print()

    today = today_count(stats)
    cycle_pos = pomodoro_count % POMODOROS_BEFORE_LONG
    print(f"  {GRAY}今日: {WHITE}{today}{GRAY} 🍅  |  サイクル: {WHITE}{cycle_pos}/{POMODOROS_BEFORE_LONG}{RESET}")
    print()
    return input(f"  選択 > ").strip()

def main():
    stats = load_stats()
    pomodoro_count = today_count(stats)

    while True:
        choice = menu(pomodoro_count, stats)

        if choice == "1":
            done = run_timer("🍅 作業中...", RED, WORK_MIN, stats, pomodoro_count)
            if done:
                add_pomodoro(stats)
                stats = load_stats()
                pomodoro_count = today_count(stats)
                clear()
                print()
                print(f"  {BOLD}{GREEN}✅ お疲れ様でした！ポモドーロ完了 🍅{RESET}")
                print()
                input(f"  {GRAY}Enter で続ける{RESET}")

        elif choice == "2":
            is_long = (pomodoro_count > 0 and pomodoro_count % POMODOROS_BEFORE_LONG == 0)
            if is_long:
                run_timer("☕ 長い休憩", CYAN, LONG_BREAK_MIN, stats, pomodoro_count)
            else:
                run_timer("🌿 短い休憩", GREEN, SHORT_BREAK_MIN, stats, pomodoro_count)
            clear()
            print(f"\n  {BOLD}{GREEN}✅ 休憩終了！{RESET}\n")
            input(f"  {GRAY}Enter で続ける{RESET}")

        elif choice == "3":
            show_stats(stats)

        elif choice == "4":
            clear()
            print(f"\n  {GRAY}また頑張りましょう！👋{RESET}\n")
            break

if __name__ == "__main__":
    main()
