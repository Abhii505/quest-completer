import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ICON_DIR = ROOT / "assets" / "icons"
TMP = Path(tempfile.gettempdir()) / "quest_icons"

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

ICONS = {
    "search": ["search"],
    "refresh": ["refresh-cw", "rotate-cw"],
    "play": ["play"],
    "stop": ["square", "octagon"],
    "clock": ["clock"],
    "gamepad": ["gamepad-2", "gamepad"],
    "folder": ["folder-open", "folder"],
    "check": ["circle-check", "check-circle", "circle-check-big"],
    "warning": ["triangle-alert", "alert-triangle"],
    "close": ["x"],
}

COLORS = {
    "light": "#c9ccd2",
    "white": "#ffffff",
    "accent": "#3ba55d",
}

CELL = 96
ICON_PX = 64


def find_edge():
    for candidate in EDGE_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    raise SystemExit("Microsoft Edge not found; needed to render icons.")


def fetch_svg(names):
    for name in names:
        url = f"https://cdn.jsdelivr.net/npm/lucide-static@0.468.0/icons/{name}.svg"
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            data = urllib.request.urlopen(request, timeout=30).read()
        except Exception:
            continue
        if b"<svg" in data:
            return name, data.decode("utf-8")
    raise SystemExit(f"Could not fetch any of: {names}")


def screenshot(html, out_path, width, height, edge):
    html_path = TMP / "page.html"
    html_path.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            edge,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={TMP / 'edge_profile'}",
            "--default-background-color=00000000",
            "--force-device-scale-factor=1",
            f"--window-size={width},{height}",
            "--virtual-time-budget=1500",
            f"--screenshot={out_path}",
            html_path.as_uri(),
        ],
        timeout=90,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return Image.open(out_path).convert("RGBA")


def render_grid(svgs, color, edge):
    cols = 4
    rows = (len(svgs) + cols - 1) // cols
    cells = "".join(f'<div class="cell">{svg}</div>' for svg in svgs)
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        "html,body{margin:0;padding:0;background:transparent;}"
        f".cell{{width:{CELL}px;height:{CELL}px;display:flex;align-items:center;"
        f"justify-content:center;color:{color};}}"
        f".cell svg{{width:{ICON_PX}px;height:{ICON_PX}px;}}"
        "</style></head><body>"
        f"<div style='display:grid;grid-template-columns:repeat({cols},{CELL}px);"
        f"grid-auto-rows:{CELL}px;width:{cols * CELL}px;'>{cells}</div>"
        "</body></html>"
    )
    out = TMP / "grid.png"
    return screenshot(html, out, cols * CELL, rows * CELL, edge), cols


def crop_icon(grid, index, cols):
    col = index % cols
    row = index // cols
    inset = (CELL - ICON_PX) // 2
    box = (
        col * CELL + inset,
        row * CELL + inset,
        col * CELL + inset + ICON_PX,
        row * CELL + inset + ICON_PX,
    )
    return grid.crop(box)


def render_app_icon(edge):
    svg = fetch_svg(ICONS["gamepad"])[1]
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        "html,body{margin:0;padding:0;background:transparent;}"
        "body{width:256px;height:256px;display:flex;align-items:center;"
        "justify-content:center;color:#3ba55d;}"
        "svg{width:200px;height:200px;}"
        "</style></head><body>" + svg + "</body></html>"
    )
    out = TMP / "app_icon.png"
    return screenshot(html, out, 256, 256, edge)


def main():
    edge = find_edge()
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)

    resolved = {}
    svgs = []
    for key, candidates in ICONS.items():
        name, svg = fetch_svg(candidates)
        resolved[key] = name
        svgs.append(svg)
        print(f"icon {key:8s} <- {name}")

    for color_name, color in COLORS.items():
        grid, cols = render_grid(svgs, color, edge)
        for index, key in enumerate(ICONS):
            icon = crop_icon(grid, index, cols)
            icon.resize((20, 20), Image.LANCZOS).save(
                ICON_DIR / f"{key}_{color_name}.png"
            )
        print(f"rendered {color_name} icons")

    grid, cols = render_grid(svgs, COLORS["accent"], edge)
    gamepad = crop_icon(grid, list(ICONS).index("gamepad"), cols)
    gamepad.resize((28, 28), Image.LANCZOS).save(ICON_DIR / "gamepad_accent_28.png")

    grid, cols = render_grid(svgs, COLORS["light"], edge)
    gamepad = crop_icon(grid, list(ICONS).index("gamepad"), cols)
    gamepad.resize((56, 56), Image.LANCZOS).save(ICON_DIR / "gamepad_light_56.png")

    app_icon = render_app_icon(edge)
    app_icon.save(ICON_DIR / "app.png")
    app_icon.save(
        ROOT / "assets" / "app.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )

    (ICON_DIR / "LICENSE.txt").write_text(
        "Icons from Lucide (https://lucide.dev), ISC License.\n"
        "Rendered to PNG for this project.\n",
        encoding="utf-8",
    )
    print("done ->", ICON_DIR)


if __name__ == "__main__":
    main()
