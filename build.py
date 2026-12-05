import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
DEV_DATA = ROOT / "data"


def run(command):
    print(">", " ".join(str(part) for part in command))
    subprocess.check_call([str(part) for part in command])


def build_sleeper():
    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onefile",
            "--noconsole",
            "--name",
            "sleeper",
            "--hidden-import",
            "tkinter",
            "--icon",
            ROOT / "assets" / "app.ico",
            "--distpath",
            DIST / "data",
            "--workpath",
            BUILD / "sleeper",
            "--specpath",
            BUILD,
            ROOT / "sleeper.py",
        ]
    )


def build_app():
    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onefile",
            "--noconsole",
            "--name",
            "QuestCompleter",
            "--icon",
            ROOT / "assets" / "app.ico",
            "--distpath",
            DIST,
            "--workpath",
            BUILD / "app",
            "--specpath",
            BUILD,
            "--paths",
            ROOT,
            ROOT / "app.py",
        ]
    )


def copy_assets():
    dest = DIST / "assets"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(ROOT / "assets", dest)


def copy_for_dev():
    DEV_DATA.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DIST / "data" / "sleeper.exe", DEV_DATA / "sleeper.exe")


def main():
    build_sleeper()
    build_app()
    copy_assets()
    copy_for_dev()
    print()
    print("Built:")
    print(" ", DIST / "QuestCompleter.exe")
    print(" ", DIST / "data" / "sleeper.exe")
    print("  dev runner:", DEV_DATA / "sleeper.exe")


if __name__ == "__main__":
    main()
