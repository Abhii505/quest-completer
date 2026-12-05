import sys
import time

DEFAULT_MINUTES = 15.0
DEFAULT_TITLE = "Discord Quest"


def parse_option(argv, name, default, cast):
    if name in argv:
        try:
            return cast(argv[argv.index(name) + 1])
        except (ValueError, IndexError):
            return default
    return default


def main():
    minutes = max(0.1, parse_option(sys.argv, "--minutes", DEFAULT_MINUTES, float))
    title = parse_option(sys.argv, "--title", DEFAULT_TITLE, str)
    deadline = time.time() + minutes * 60

    try:
        import tkinter as tk
    except Exception:
        while time.time() < deadline:
            time.sleep(1)
        return

    root = tk.Tk()
    root.title(title)
    root.geometry("340x150")
    root.resizable(False, False)
    label = tk.Label(root, font=("Segoe UI", 12), justify="center", text=title)
    label.pack(expand=True, fill="both")

    def tick():
        remaining = deadline - time.time()
        if remaining <= 0:
            root.destroy()
            return
        minutes_left, seconds_left = divmod(int(remaining), 60)
        label.config(
            text=f"{title}\n\n{minutes_left:02d}:{seconds_left:02d} remaining\n"
            "Close this window to stop"
        )
        root.after(500, tick)

    tick()
    root.mainloop()


if __name__ == "__main__":
    main()
