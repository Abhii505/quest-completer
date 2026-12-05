import shutil
import subprocess
import time

CREATE_NO_WINDOW = 0x08000000


def choose_executable(game):
    executables = game.get("executables") or []
    return executables[0] if executables else None


def _safe_parts(exe_name):
    parts = [part for part in exe_name.replace("\\", "/").split("/") if part]
    if not parts or any(part in (".", "..") for part in parts):
        raise RuntimeError("The game list returned an unsafe executable path.")
    if ":" in parts[0]:
        raise RuntimeError("The game list returned an unsafe executable path.")
    return parts


def _kill_using(path):
    target = str(path).replace("'", "''")
    script = (
        "$t='" + target + "';"
        "Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |"
        "Where-Object { $_.ExecutablePath -and ($_.ExecutablePath -ieq $t) } |"
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            creationflags=CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        return True
    except Exception:
        return False


def _copy_with_retry(source, target, attempts=6):
    last_error = None
    for attempt in range(attempts):
        try:
            shutil.copy2(source, target)
            return
        except PermissionError as exc:
            last_error = exc
            _kill_using(target)
            time.sleep(0.4 + 0.3 * attempt)
    if target.exists() and target.stat().st_size == source.stat().st_size:
        return
    raise RuntimeError(
        f"Could not write the dummy game file:\n{target}\n\n"
        "It is locked by another process. Close any leftover dummy window for "
        "this game (or end it in Task Manager) and try again."
    ) from last_error


def prepare(game, games_root, sleeper, minutes):
    exe_name = choose_executable(game)
    if not exe_name:
        raise RuntimeError("This game has no Windows executable entry.")
    folder = games_root / str(game["id"])
    folder.mkdir(parents=True, exist_ok=True)
    target = folder.joinpath(*_safe_parts(exe_name))
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.stat().st_size != sleeper.stat().st_size:
        _copy_with_retry(sleeper, target)
    return target, folder


def launch(target, folder, minutes, title):
    return subprocess.Popen(
        [str(target), "--minutes", str(minutes), "--title", str(title)],
        cwd=str(folder),
        creationflags=CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def stop(process):
    if process is None or process.poll() is not None:
        return
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            creationflags=CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        try:
            process.kill()
        except Exception:
            pass
