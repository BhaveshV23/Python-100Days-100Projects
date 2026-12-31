import tkinter as tk
from tkinter import filedialog, messagebox, ttk

IDLE_SECONDS = 5.0
TICK_MS = 50


class DangerousWritingApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Dangerous Writing Desktop")
        self.root.geometry("920x640")
        self.root.minsize(680, 480)

        self.idle_remaining = IDLE_SECONDS
        self.last_text_len = 0
        self.active = False
        self.wiped_count = 0
        self.tick_job: str | None = None

        self.session_var = tk.StringVar(value="Free")
        self.session_seconds_left: float | None = None

        self._build_ui()
        self._bind_events()
        self._schedule_tick()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=(14, 10))
        top.pack(fill=tk.X)

        ttk.Label(top, text="Dangerous Writing", font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT)

        controls = ttk.Frame(top)
        controls.pack(side=tk.RIGHT)

        ttk.Label(controls, text="Session:").pack(side=tk.LEFT, padx=(0, 4))
        session_box = ttk.Combobox(
            controls,
            values=["Free", "3 min", "5 min", "10 min"],
            textvariable=self.session_var,
            state="readonly",
            width=8,
        )
        session_box.pack(side=tk.LEFT, padx=(0, 10))
        session_box.bind("<<ComboboxSelected>>", self._on_session_change)

        self.save_btn = ttk.Button(controls, text="Save Draft", command=self.save_draft, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Button(controls, text="Clear", command=self.wipe_draft).pack(side=tk.LEFT)

        # Countdown bar
        bar_frame = ttk.Frame(self.root, padding=(14, 0, 14, 8))
        bar_frame.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="Start typing — 5.0s idle limit begins on your first keystroke.")
        ttk.Label(bar_frame, textvariable=self.status_var, font=("Segoe UI", 10, "bold")).pack(
            side=tk.LEFT
        )

        self.stats_var = tk.StringVar(value="0 words  |  0 wipes")
        ttk.Label(bar_frame, textvariable=self.stats_var, foreground="#64748B").pack(side=tk.RIGHT)

        self.progress_canvas = tk.Canvas(bar_frame, height=8, highlightthickness=0, bg="#E2E8F0")
        self.progress_canvas.pack(fill=tk.X, pady=(6, 0))
        self.progress_rect = self.progress_canvas.create_rectangle(0, 0, 900, 8, fill="#0F766E", width=0)
        self.progress_canvas.bind("<Configure>", self._draw_progress_bar)

        # Writing surface
        editor_wrap = ttk.Frame(self.root, padding=(14, 0, 14, 14))
        editor_wrap.pack(fill=tk.BOTH, expand=True)

        self.text = tk.Text(
            editor_wrap,
            wrap=tk.WORD,
            font=("Georgia", 16),
            padx=28,
            pady=24,
            relief=tk.FLAT,
            undo=False,
            bg="#0F172A",
            fg="#F8FAFC",
            insertbackground="#38BDF8",
        )
        scrollbar = ttk.Scrollbar(editor_wrap, orient=tk.VERTICAL, command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.text.focus_set()

    def _bind_events(self) -> None:
        self.text.bind("<KeyRelease>", self._on_key_release)
        self.text.bind("<<Paste>>", self._on_paste)
        self.progress_canvas.bind("<Configure>", self._draw_progress_bar)

    def _on_session_change(self, _event: tk.Event) -> None:
        choice = self.session_var.get()
        mapping = {"Free": None, "3 min": 180.0, "5 min": 300.0, "10 min": 600.0}
        self.session_seconds_left = mapping.get(choice)
        self._update_save_button()

    def _on_paste(self, _event: tk.Event) -> str:
        # Keep the challenge focused on live typing
        return "break"

    def _on_key_release(self, _event: tk.Event) -> None:
        content = self.text.get("1.0", "end-1c")
        if content:
            if not self.active:
                self.active = True
                if self.session_seconds_left is None and self.session_var.get() != "Free":
                    self._on_session_change(tk.Event())
            self.idle_remaining = IDLE_SECONDS
            self.last_text_len = len(content)
        else:
            self.active = False
            self.idle_remaining = IDLE_SECONDS
            self.last_text_len = 0

        self._update_stats(content)
        self._update_save_button()

    def _update_stats(self, content: str) -> None:
        words = len(content.split()) if content.strip() else 0
        self.stats_var.set(f"{words} word{'s' if words != 1 else ''}  |  {self.wiped_count} wipe{'s' if self.wiped_count != 1 else ''}")

    def _update_save_button(self) -> None:
        has_text = bool(self.text.get("1.0", "end-1c").strip())
        if self.session_seconds_left == 0.0 and has_text:
            self.save_btn.config(state=tk.NORMAL)
        elif has_text and self.session_var.get() == "Free":
            self.save_btn.config(state=tk.NORMAL)
        else:
            self.save_btn.config(state=tk.DISABLED)

    def wipe_draft(self) -> None:
        had_text = bool(self.text.get("1.0", "end-1c").strip())
        self.text.delete("1.0", tk.END)
        self.active = False
        self.idle_remaining = IDLE_SECONDS
        self.last_text_len = 0

        if had_text:
            self.wiped_count += 1
            self.status_var.set("Too slow — everything was deleted. Start typing again.")
            self._flash_danger()
        else:
            self.status_var.set("Start typing — 5.0s idle limit begins on your first keystroke.")

        self._update_stats("")
        self._update_save_button()
        self._draw_progress_bar()

    def _flash_danger(self) -> None:
        self.text.configure(bg="#7F1D1D")
        self.root.after(220, lambda: self.text.configure(bg="#0F172A"))

    def save_draft(self) -> None:
        content = self.text.get("1.0", "end-1c")
        if not content.strip():
            messagebox.showinfo("Nothing to Save", "Write some text first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Your Draft",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("Markdown", "*.md"), ("All files", "*.*")],
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(content)
            messagebox.showinfo("Saved", f"Draft saved to:\n{path}")
        except OSError as exc:
            messagebox.showerror("Save Error", f"Could not save file:\n{exc}")

    def _draw_progress_bar(self, _event: tk.Event | None = None) -> None:
        width = max(1, self.progress_canvas.winfo_width())
        ratio = max(0.0, min(1.0, self.idle_remaining / IDLE_SECONDS))
        fill_w = width * ratio

        if ratio > 0.55:
            color = "#0F766E"
            bg = "#0F172A"
        elif ratio > 0.25:
            color = "#D97706"
            bg = "#271E12"
        else:
            color = "#DC2626"
            bg = "#3B1118"

        self.progress_canvas.coords(self.progress_rect, 0, 0, fill_w, 8)
        self.progress_canvas.itemconfigure(self.progress_rect, fill=color)
        if self.active:
            self.text.configure(bg=bg)

    def _tick(self) -> None:
        dt = TICK_MS / 1000.0
        content = self.text.get("1.0", "end-1c")

        if self.active and content:
            self.idle_remaining = max(0.0, self.idle_remaining - dt)

            if self.session_seconds_left is not None and self.session_seconds_left > 0:
                self.session_seconds_left = max(0.0, self.session_seconds_left - dt)
                mins, secs = divmod(int(self.session_seconds_left), 60)
                session_note = f"  •  Session: {mins:02d}:{secs:02d}"
                if self.session_seconds_left == 0.0:
                    self.active = False
                    self.status_var.set("Session complete! Your draft is safe — click Save Draft.")
                    self._update_save_button()
            else:
                session_note = ""

            if self.active:
                self.status_var.set(f"Keep typing: {self.idle_remaining:.1f}s left{session_note}")
                if self.idle_remaining <= 0.0:
                    self.wipe_draft()
        else:
            self.idle_remaining = IDLE_SECONDS

        self._draw_progress_bar()
        self._schedule_tick()

    def _schedule_tick(self) -> None:
        self.tick_job = self.root.after(TICK_MS, self._tick)


def main() -> None:
    root = tk.Tk()
    DangerousWritingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()