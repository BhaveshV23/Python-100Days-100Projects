import json
import random
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

SAMPLE_PASSAGES = [
    (
        "Small daily habits compound faster than occasional bursts of effort. "
        "Keep your posture relaxed, look slightly ahead of the cursor, and focus "
        "on rhythm before chasing raw speed."
    ),
    (
        "Good software is easy to read long after the author forgets why a "
        "function was written. Clear names, short modules, and predictable state "
        "save hours during debugging."
    ),
    (
        "Consistent practice turns awkward finger movements into muscle memory. "
        "When you hit an error, pause for a fraction of a second, reset your "
        "hands, and continue smoothly."
    ),
    (
        "A fast typist rarely rushes every keystroke. Instead, common letter "
        "pairs flow together automatically while accuracy stays above ninety-five "
        "percent across the entire paragraph."
    ),
]

STATS_FILE = Path(__file__).with_name("typing_stats.json")


class TypingSpeedApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Typing Speed Test — Tkinter")
        self.root.geometry("880x620")
        self.root.minsize(720, 520)

        self.duration_var = tk.IntVar(value=60)
        self.target_text = ""
        self.start_time: float | None = None
        self.timer_job: str | None = None
        self.finished = False
        self.best_wpm = self._load_best_wpm()

        self.wpm_var = tk.StringVar(value="0.0")
        self.acc_var = tk.StringVar(value="100.0%")
        self.time_var = tk.StringVar(value="60s")
        self.best_var = tk.StringVar(value=f"{self.best_wpm:.1f} WPM")
        self.summary_var = tk.StringVar(
            value="Start typing in the box below to begin. Average is ~40 WPM; 100+ WPM is fast."
        )

        self._build_ui()
        self.reset_test(pick_new_text=True)

    def _load_best_wpm(self) -> float:
        if not STATS_FILE.exists():
            return 0.0
        try:
            data = json.loads(STATS_FILE.read_text(encoding="utf-8"))
            return float(data.get("best_net_wpm", 0.0))
        except (OSError, ValueError, TypeError):
            return 0.0

    def _save_best_wpm(self, wpm: float) -> None:
        try:
            STATS_FILE.write_text(
                json.dumps({"best_net_wpm": round(wpm, 2)}, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill=tk.BOTH, expand=True)

        # Header + controls
        top = ttk.Frame(outer)
        top.pack(fill=tk.X, pady=(0, 14))

        ttk.Label(top, text="Typing Speed Test", font=("Segoe UI", 20, "bold")).pack(side=tk.LEFT)

        controls = ttk.Frame(top)
        controls.pack(side=tk.RIGHT)

        ttk.Label(controls, text="Duration:").pack(side=tk.LEFT, padx=(0, 6))
        duration_box = ttk.Combobox(
            controls,
            values=[15, 30, 60, 120],
            width=5,
            state="readonly",
        )
        duration_box.set(60)
        duration_box.pack(side=tk.LEFT, padx=(0, 10))
        duration_box.bind("<<ComboboxSelected>>", self._on_duration_change)

        ttk.Button(controls, text="New Passage", command=lambda: self.reset_test(True)).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(controls, text="Restart", command=lambda: self.reset_test(False)).pack(side=tk.LEFT)

        # Live metrics bar
        stats = ttk.Frame(outer)
        stats.pack(fill=tk.X, pady=(0, 14))
        for idx in range(4):
            stats.columnconfigure(idx, weight=1, uniform="stats")

        self._make_stat_card(stats, 0, "Net WPM", self.wpm_var)
        self._make_stat_card(stats, 1, "Accuracy", self.acc_var)
        self._make_stat_card(stats, 2, "Time Left", self.time_var)
        self._make_stat_card(stats, 3, "Personal Best", self.best_var)

        # Sample text display
        ttk.Label(outer, text="Sample Passage", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        self.passage_box = tk.Text(
            outer,
            height=6,
            wrap=tk.WORD,
            font=("Consolas", 14),
            padx=14,
            pady=12,
            relief=tk.SOLID,
            borderwidth=1,
            bg="#F8FAFC",
            fg="#64748B",
            state=tk.DISABLED,
        )
        self.passage_box.pack(fill=tk.X, pady=(0, 14))
        self.passage_box.tag_configure("correct", foreground="#0F766E")
        self.passage_box.tag_configure("wrong", foreground="#DC2626", background="#FEE2E2")
        self.passage_box.tag_configure("current", background="#DBEAFE", foreground="#0F172A")
        self.passage_box.tag_configure("pending", foreground="#64748B")

        # Typing input box
        ttk.Label(outer, text="Your Input", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        self.input_box = tk.Text(
            outer,
            height=6,
            wrap=tk.WORD,
            font=("Consolas", 14),
            padx=14,
            pady=12,
            relief=tk.SOLID,
            borderwidth=1,
            undo=True,
        )
        self.input_box.pack(fill=tk.BOTH, expand=True, pady=(0, 12))
        self.input_box.bind("<KeyRelease>", self._on_key_release)
        self.input_box.bind("<<Paste>>", lambda _e: "break")

        # Benchmark & results footer
        ttk.Label(outer, textvariable=self.summary_var, font=("Segoe UI", 10), wraplength=820).pack(
            anchor="w"
        )

    def _make_stat_card(self, parent: ttk.Frame, col: int, title: str, var: tk.StringVar) -> None:
        card = ttk.Labelframe(parent, text=title, padding=10)
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0))
        ttk.Label(card, textvariable=var, font=("Segoe UI", 18, "bold")).pack(anchor="w")

    def _on_duration_change(self, event: tk.Event) -> None:
        widget = event.widget
        self.duration_var.set(int(widget.get()))
        self.reset_test(pick_new_text=False)

    def reset_test(self, pick_new_text: bool) -> None:
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        self.start_time = None
        self.finished = False

        if pick_new_text or not self.target_text:
            candidates = [p for p in SAMPLE_PASSAGES if p != self.target_text] or SAMPLE_PASSAGES
            self.target_text = random.choice(candidates)

        self.input_box.config(state=tk.NORMAL)
        self.input_box.delete("1.0", tk.END)
        self.input_box.focus_set()

        self.wpm_var.set("0.0")
        self.acc_var.set("100.0%")
        self.time_var.set(f"{self.duration_var.get()}s")
        self.summary_var.set(
            "Start typing in the box below to begin. Average is ~40 WPM; 100+ WPM is fast."
        )
        self._render_passage("")

    def _on_key_release(self, _event: tk.Event) -> None:
        if self.finished:
            return

        typed = self.input_box.get("1.0", "end-1c")

        if typed and self.start_time is None:
            self.start_time = time.perf_counter()
            self._tick_timer()

        self._render_passage(typed)
        self._update_metrics(typed, final=False)

        if len(typed) >= len(self.target_text):
            self._finish_test(reason="Passage completed")

    def _tick_timer(self) -> None:
        if self.finished or self.start_time is None:
            return

        elapsed = time.perf_counter() - self.start_time
        remaining = max(0, int(self.duration_var.get() - elapsed + 0.999))
        self.time_var.set(f"{remaining}s")

        typed = self.input_box.get("1.0", "end-1c")
        self._update_metrics(typed, final=False)

        if elapsed >= self.duration_var.get():
            self._finish_test(reason="Time up")
            return

        self.timer_job = self.root.after(200, self._tick_timer)

    def _update_metrics(self, typed: str, final: bool) -> tuple[float, float, float]:
        elapsed_min = (
            max((time.perf_counter() - self.start_time) / 60.0, 1.0 / 60.0)
            if self.start_time is not None
            else 1.0 / 60.0
        )

        compared_len = min(len(typed), len(self.target_text))
        correct_chars = sum(
            1 for i in range(compared_len) if typed[i] == self.target_text[i]
        )
        errors = max(0, len(typed) - correct_chars)

        gross_wpm = (len(typed) / 5.0) / elapsed_min if typed else 0.0
        net_wpm = max(0.0, ((len(typed) - errors) / 5.0) / elapsed_min) if typed else 0.0
        accuracy = (correct_chars / len(typed) * 100.0) if typed else 100.0

        self.wpm_var.set(f"{net_wpm:.1f}")
        self.acc_var.set(f"{accuracy:.1f}%")

        if final:
            tier = self._speed_tier(net_wpm)
            self.summary_var.set(
                f"Done — Net WPM: {net_wpm:.1f} | Gross WPM: {gross_wpm:.1f} | "
                f"Accuracy: {accuracy:.1f}% | Errors: {errors} | Rating: {tier}"
            )

        return net_wpm, gross_wpm, accuracy

    @staticmethod
    def _speed_tier(net_wpm: float) -> str:
        if net_wpm >= 100:
            return "Fast (100+ WPM benchmark)"
        if net_wpm >= 65:
            return "Above average"
        if net_wpm >= 40:
            return "Average (~40 WPM)"
        return "Building speed"

    def _finish_test(self, reason: str) -> None:
        if self.finished:
            return
        self.finished = True

        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        typed = self.input_box.get("1.0", "end-1c")
        self.input_box.config(state=tk.DISABLED)
        self.time_var.set("0s")

        net_wpm, _, _ = self._update_metrics(typed, final=True)
        if net_wpm > self.best_wpm:
            self.best_wpm = net_wpm
            self.best_var.set(f"{self.best_wpm:.1f} WPM")
            self._save_best_wpm(self.best_wpm)
            self.summary_var.set(f"{reason}! New personal best: {self.summary_var.get()}")

    def _render_passage(self, typed: str) -> None:
        self.passage_box.config(state=tk.NORMAL)
        self.passage_box.delete("1.0", tk.END)
        self.passage_box.insert("1.0", self.target_text)

        for i, ch in enumerate(self.target_text):
            start_idx = f"1.0+{i}c"
            end_idx = f"1.0+{i + 1}c"
            if i < len(typed):
                tag = "correct" if typed[i] == ch else "wrong"
            elif i == len(typed):
                tag = "current"
            else:
                tag = "pending"
            self.passage_box.tag_add(tag, start_idx, end_idx)

        self.passage_box.config(state=tk.DISABLED)


def main() -> None:
    root = tk.Tk()
    TypingSpeedApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()