import ctypes
import os
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from core import discord_api, paths, runner

APP_TITLE = "Quest Completer"
DEFAULT_MINUTES = 15
MAX_RESULTS = 1000

BG = "#1b1c1f"
PANEL = "#242629"
ELEV = "#2d2f34"
INPUT = "#1f2124"
BORDER = "#383b41"
TEXT = "#e9eaed"
MUTED = "#9aa0a8"
ACCENT = "#3ba55d"
ACCENT_HOVER = "#2f8b4c"
RED = "#d83c3e"
RED_HOVER = "#b02f31"
ROW_ALT = "#282b2f"


def enable_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def enable_dark_titlebar(root):
    try:
        hwnd = int(root.wm_frame(), 16)
        value = ctypes.c_int(1)
        for attribute in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
            ) == 0:
                break
    except Exception:
        pass


class Icons:
    def __init__(self):
        self._cache = {}
        self._dir = paths.assets_dir() / "icons"

    def get(self, name):
        if name in self._cache:
            return self._cache[name]
        image = None
        path = self._dir / f"{name}.png"
        if path.exists():
            try:
                image = tk.PhotoImage(file=str(path))
            except tk.TclError:
                image = None
        self._cache[name] = image
        return image


class QuestApp:
    def __init__(self, root):
        self.root = root
        self.icons = Icons()
        self.games = []
        self.filtered = []
        self.by_iid = {}
        self.session = None
        self.timer_id = None
        self.filter_job = None
        self._build_style()
        self._build_ui()
        self._set_window_icon()
        self._load_games_async(force=False)

    def _build_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))

        style.configure(
            "Games.Treeview",
            background=PANEL,
            fieldbackground=PANEL,
            foreground=TEXT,
            borderwidth=0,
            rowheight=30,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Games.Treeview.Heading",
            background=ELEV,
            foreground=MUTED,
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padding=(8, 8),
        )
        style.map("Games.Treeview.Heading", background=[("active", ELEV)])
        style.map(
            "Games.Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", "#ffffff")],
        )
        style.layout("Games.Treeview", [("Games.Treeview.treearea", {"sticky": "nswe"})])

        style.configure(
            "Ghost.TButton",
            background=ELEV,
            foreground=TEXT,
            borderwidth=0,
            focusthickness=0,
            padding=(12, 8),
            font=("Segoe UI", 10),
        )
        style.map(
            "Ghost.TButton",
            background=[("active", "#36393f"), ("pressed", "#3c4046"), ("disabled", "#26282c")],
            foreground=[("disabled", MUTED)],
        )
        style.configure(
            "Start.TButton",
            background=ACCENT,
            foreground="#ffffff",
            borderwidth=0,
            focusthickness=0,
            padding=(18, 10),
            font=("Segoe UI Semibold", 10),
        )
        style.map(
            "Start.TButton",
            background=[("active", ACCENT_HOVER), ("pressed", ACCENT_HOVER), ("disabled", "#2a3a30")],
            foreground=[("disabled", "#7f9c88")],
        )
        style.configure(
            "Stop.TButton",
            background=RED,
            foreground="#ffffff",
            borderwidth=0,
            focusthickness=0,
            padding=(18, 10),
            font=("Segoe UI Semibold", 10),
        )
        style.map(
            "Stop.TButton",
            background=[("active", RED_HOVER), ("pressed", RED_HOVER), ("disabled", "#3a2a2b")],
            foreground=[("disabled", "#a98586")],
        )

        style.configure(
            "Quest.Horizontal.TProgressbar",
            troughcolor=INPUT,
            background=ACCENT,
            borderwidth=0,
            thickness=8,
        )
        style.configure(
            "TSpinbox",
            fieldbackground=INPUT,
            background=ELEV,
            foreground=TEXT,
            arrowcolor=MUTED,
            bordercolor=BORDER,
            lightcolor=INPUT,
            darkcolor=INPUT,
            insertcolor=TEXT,
        )
        style.configure(
            "Vertical.TScrollbar",
            background=ELEV,
            troughcolor=PANEL,
            bordercolor=PANEL,
            arrowcolor=MUTED,
            gripcount=0,
        )
        style.map("Vertical.TScrollbar", background=[("active", "#3a3d43")])

    def _build_ui(self):
        root = self.root
        root.configure(bg=BG)
        root.title(APP_TITLE)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)
        self._build_header()
        self._build_toolbar()
        self._build_list()
        self._build_controls()
        self._build_footer()
        root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_header(self):
        header = tk.Frame(self.root, bg=PANEL, height=64)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        tk.Frame(header, bg=BORDER, height=1).place(relx=0, rely=1.0, relwidth=1, anchor="sw")

        left = tk.Frame(header, bg=PANEL)
        left.pack(side="left", padx=18, pady=10)
        icon = self.icons.get("gamepad_accent_28")
        if icon:
            tk.Label(left, image=icon, bg=PANEL).pack(side="left", padx=(0, 12))
        texts = tk.Frame(left, bg=PANEL)
        texts.pack(side="left")
        tk.Label(
            texts, text="Quest Completer", bg=PANEL, fg=TEXT,
            font=("Segoe UI Semibold", 14),
        ).pack(anchor="w")
        tk.Label(
            texts, text="Simulate games for Discord quests", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w")

        self.count_var = tk.StringVar(value="loading")
        tk.Label(
            header, textvariable=self.count_var, bg=ELEV, fg=MUTED,
            font=("Segoe UI", 9), padx=10, pady=4,
        ).pack(side="right", padx=18)

    def _build_toolbar(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.grid(row=1, column=0, sticky="ew", padx=18, pady=(14, 8))
        bar.columnconfigure(0, weight=1)

        self.search_wrap = tk.Frame(
            bar, bg=INPUT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BORDER,
        )
        self.search_wrap.grid(row=0, column=0, sticky="ew")
        self.search_wrap.columnconfigure(1, weight=1)
        icon = self.icons.get("search_light")
        if icon:
            tk.Label(self.search_wrap, image=icon, bg=INPUT).grid(
                row=0, column=0, padx=(10, 6), pady=9
            )
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._schedule_filter())
        self.search_entry = tk.Entry(
            self.search_wrap, textvariable=self.search_var, bg=INPUT, fg=TEXT,
            insertbackground=TEXT, relief="flat", bd=0, font=("Segoe UI", 10),
        )
        self.search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=9)
        self.search_entry.bind(
            "<FocusIn>", lambda e: self.search_wrap.configure(highlightbackground=ACCENT)
        )
        self.search_entry.bind(
            "<FocusOut>", lambda e: self.search_wrap.configure(highlightbackground=BORDER)
        )

        self.refresh_btn = ttk.Button(
            bar, text="Refresh", image=self.icons.get("refresh_light"),
            compound="left", style="Ghost.TButton", command=self._refresh,
        )
        self.refresh_btn.grid(row=0, column=1, padx=(10, 0))

    def _build_list(self):
        wrap = tk.Frame(self.root, bg=BORDER)
        wrap.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 10))
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(0, weight=1)
        inner = tk.Frame(wrap, bg=PANEL)
        inner.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        inner.columnconfigure(0, weight=1)
        inner.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            inner, columns=("game", "exe"), show="headings",
            style="Games.Treeview", selectmode="browse", height=8,
        )
        self.tree.heading("game", text="Game")
        self.tree.heading("exe", text="Executable")
        self.tree.column("game", anchor="w", width=500, stretch=True)
        self.tree.column("exe", anchor="e", width=250, stretch=False)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            inner, orient="vertical", command=self.tree.yview, style="Vertical.TScrollbar"
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.tag_configure("even", background=ROW_ALT)
        self.tree.tag_configure("odd", background=PANEL)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._update_selection_hint())
        self.tree.bind("<Double-1>", lambda e: self._start())

        self.empty = tk.Label(
            inner, image=self.icons.get("gamepad_light_56"),
            text="Search for the game your quest is for",
            compound="top", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 10), justify="center", padx=10, pady=10,
        )
        self.empty.place(relx=0.5, rely=0.5, anchor="center")

    def _build_controls(self):
        panel = tk.Frame(self.root, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        panel.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 10))
        panel.columnconfigure(2, weight=1)

        duration = tk.Frame(panel, bg=PANEL)
        duration.grid(row=0, column=0, padx=(16, 0), pady=14, sticky="w")
        clock = self.icons.get("clock_light")
        if clock:
            tk.Label(duration, image=clock, bg=PANEL).pack(side="left", padx=(0, 6))
        tk.Label(
            duration, text="Duration", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)
        ).pack(side="left")
        self.minutes_var = tk.StringVar(value=str(DEFAULT_MINUTES))
        ttk.Spinbox(
            duration, from_=1, to=180, width=4, textvariable=self.minutes_var,
            style="TSpinbox", justify="center",
        ).pack(side="left", padx=(8, 4))
        tk.Label(duration, text="min", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(
            side="left"
        )

        buttons = tk.Frame(panel, bg=PANEL)
        buttons.grid(row=0, column=1, padx=16, pady=14)
        self.start_btn = ttk.Button(
            buttons, text="Start", image=self.icons.get("play_white"),
            compound="left", style="Start.TButton", command=self._start,
        )
        self.start_btn.pack(side="left", padx=(0, 8))
        self.stop_btn = ttk.Button(
            buttons, text="Stop", image=self.icons.get("stop_white"),
            compound="left", style="Stop.TButton", command=self._stop, state="disabled",
        )
        self.stop_btn.pack(side="left")

        progress_area = tk.Frame(panel, bg=PANEL)
        progress_area.grid(row=0, column=2, sticky="ew", padx=(0, 16))
        progress_area.columnconfigure(0, weight=1)
        progress_holder = tk.Frame(progress_area, bg=PANEL)
        progress_holder.grid(row=0, column=0, sticky="ew", pady=20)
        progress_holder.columnconfigure(1, weight=1)
        tk.Label(
            progress_holder, text="Progress", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8),
        ).grid(row=0, column=0, padx=(0, 8))
        self.progress = ttk.Progressbar(
            progress_holder, mode="determinate", maximum=100,
            style="Quest.Horizontal.TProgressbar",
        )
        self.progress.grid(row=0, column=1, sticky="ew")

    def _build_footer(self):
        footer = tk.Frame(self.root, bg=BG)
        footer.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 12))
        footer.columnconfigure(0, weight=1)
        self.status_var = tk.StringVar(value="Loading game list...")
        self.status_label = tk.Label(
            footer, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Segoe UI", 9), anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="ew")
        self.folder_btn = ttk.Button(
            footer, text="Games folder", image=self.icons.get("folder_light"),
            compound="left", style="Ghost.TButton", command=self._open_games_folder,
        )
        self.folder_btn.grid(row=0, column=1, sticky="e", padx=(12, 0))

    def _set_window_icon(self):
        ico = paths.assets_dir() / "app.ico"
        if ico.exists():
            try:
                self.root.iconbitmap(default=str(ico))
                return
            except tk.TclError:
                pass
        png = paths.assets_dir() / "icons" / "app.png"
        if png.exists():
            try:
                self._app_icon = tk.PhotoImage(file=str(png))
                self.root.iconphoto(True, self._app_icon)
            except tk.TclError:
                pass

    def _set_status(self, text, color=MUTED):
        self.status_var.set(text)
        self.status_label.configure(fg=color)

    def _load_games_async(self, force):
        self._set_status(
            "Refreshing game list from Discord..." if force else "Loading game list..."
        )
        threading.Thread(
            target=self._load_worker, kwargs={"force": force}, daemon=True
        ).start()

    def _load_worker(self, force):
        try:
            games = discord_api.get_games(paths.cache_path(), force=force)
            self.root.after(0, lambda: self._on_games_loaded(games, None))
        except Exception as exc:
            self.root.after(0, lambda: self._on_games_loaded(None, exc))

    def _refresh(self):
        self.refresh_btn.configure(state="disabled")
        self._load_games_async(force=True)

    def _on_games_loaded(self, games, error):
        self.refresh_btn.configure(state="normal")
        if games is None:
            self._set_status("Could not load the game list. Check your connection.", RED)
            messagebox.showerror("Game list error", str(error))
            return
        self.games = games
        self.count_var.set(f"{len(games):,} games")
        self._apply_filter()

    def _schedule_filter(self):
        if self.filter_job is not None:
            self.root.after_cancel(self.filter_job)
        self.filter_job = self.root.after(150, self._apply_filter)

    def _apply_filter(self):
        self.filter_job = None
        query = self.search_var.get().strip().lower()
        if query:
            matches = [
                game
                for game in self.games
                if query in game["name"].lower()
                or any(query in alias.lower() for alias in game["aliases"])
            ]
        else:
            matches = self.games
        total = len(matches)
        shown = matches[:MAX_RESULTS]
        self.filtered = shown
        self.by_iid = {}

        children = self.tree.get_children()
        if children:
            self.tree.delete(*children)
        for index, game in enumerate(shown):
            exe = game["executables"][0] if game["executables"] else ""
            exe_name = exe.replace("\\", "/").rsplit("/", 1)[-1] if exe else ""
            iid = str(game["id"])
            self.by_iid[iid] = game
            self.tree.insert(
                "", "end", iid=iid, values=(game["name"], exe_name),
                tags=("even" if index % 2 else "odd",),
            )

        if shown:
            self.empty.place_forget()
            first = str(shown[0]["id"])
            self.tree.selection_set(first)
            self.tree.focus(first)
            self.tree.see(first)
            self.tree.yview_moveto(0)
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")

        if query:
            if total > MAX_RESULTS:
                self._set_status(
                    f"{total:,} matches - showing first {MAX_RESULTS:,}. Keep typing to narrow."
                )
            else:
                self._set_status(f"{total:,} matches.")
        else:
            hint = "enable Discord Game Activity for detection"
            if total > MAX_RESULTS:
                self._set_status(
                    f"Showing first {MAX_RESULTS:,} of {total:,} games - {hint}."
                )
            else:
                self._set_status(f"{total:,} games available - {hint}.")

    def _update_selection_hint(self):
        if self.session is not None:
            return
        selection = self.tree.selection()
        if not selection:
            return
        game = self.by_iid.get(selection[0])
        if not game:
            return
        exe = game["executables"][0] if game["executables"] else "no executable"
        self._set_status(f"{game['name']}  -  {exe}")

    def _start(self):
        if self.session is not None:
            return
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("No game selected", "Search and select a game first.")
            return
        game = self.by_iid.get(selection[0])
        if not game:
            return
        try:
            minutes = float(self.minutes_var.get())
        except ValueError:
            messagebox.showerror("Invalid duration", "Enter a number of minutes.")
            return
        if minutes <= 0:
            messagebox.showerror("Invalid duration", "Minutes must be greater than zero.")
            return
        sleeper = paths.sleeper_path()
        if not sleeper.exists():
            messagebox.showerror(
                "Missing runner",
                f"Runner not found:\n{sleeper}\n\nBuild the project with build.py first.",
            )
            return
        try:
            target, folder = runner.prepare(game, paths.games_dir(), sleeper, minutes)
            process = runner.launch(target, folder, minutes, game["name"])
        except Exception as exc:
            messagebox.showerror("Failed to start", str(exc))
            return
        self.session = {
            "game": game,
            "process": process,
            "target": target,
            "end": time.time() + minutes * 60,
            "minutes": minutes,
        }
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress["value"] = 0
        self._set_status(f"Running {target.name}...", ACCENT)
        self._tick()

    def _tick(self):
        if self.session is None:
            return
        remaining = self.session["end"] - time.time()
        total = self.session["minutes"] * 60
        if remaining <= 0:
            self._finish("Done. Quest playtime should now be complete.", ACCENT)
            return
        if self.session["process"].poll() is not None:
            if remaining <= 10:
                self._finish("Done. Quest playtime should now be complete.", ACCENT)
            else:
                self._finish("The dummy game process exited early.", RED)
            return
        self.progress["value"] = max(0.0, min(100.0, 100.0 * (1 - remaining / total)))
        minutes, seconds = divmod(int(remaining), 60)
        self._set_status(
            f"Running {self.session['target'].name}  -  {minutes:02d}:{seconds:02d} remaining",
            ACCENT,
        )
        self.timer_id = self.root.after(1000, self._tick)

    def _clear_timer(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def _finish(self, message, color=MUTED):
        if self.session is not None:
            runner.stop(self.session["process"])
        self._clear_timer()
        self.session = None
        self.progress["value"] = 0
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self._set_status(message, color)

    def _stop(self):
        if self.session is None:
            return
        runner.stop(self.session["process"])
        self._clear_timer()
        self.session = None
        self.progress["value"] = 0
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self._set_status("Stopped.")

    def _open_games_folder(self):
        try:
            os.startfile(str(paths.games_dir()))
        except Exception as exc:
            messagebox.showerror("Could not open folder", str(exc))

    def _on_close(self):
        if self.filter_job is not None:
            try:
                self.root.after_cancel(self.filter_job)
            except tk.TclError:
                pass
        if self.session is not None:
            runner.stop(self.session["process"])
        self.root.destroy()


def main():
    enable_dpi()
    root = tk.Tk()
    root.geometry("860x660")
    root.minsize(700, 560)
    QuestApp(root)
    root.update_idletasks()
    width = 860
    height = 660
    x = max(0, (root.winfo_screenwidth() - width) // 2)
    y = max(0, (root.winfo_screenheight() - height) // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")
    enable_dark_titlebar(root)
    root.mainloop()


if __name__ == "__main__":
    main()
