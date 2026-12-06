"""Generate app.ico + folder-icons/*.ico (Slipuzz Zapret v2.0 styling)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from icons import make_app_icon_ico, make_app_icon_png, make_folder_icon_ico

SRC = Path(__file__).parent
FOLDER = SRC / "folder-icons"
FOLDER.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    make_app_icon_ico(256, None, str(SRC / "app.ico"))
    make_app_icon_png(256, None, str(SRC / "app.png"))
    make_folder_icon_ico("main", str(FOLDER / "folder-main.ico"))
    make_folder_icon_ico("engine", str(FOLDER / "folder-engine.ico"))
    make_folder_icon_ico("lists", str(FOLDER / "folder-lists.ico"))
    make_folder_icon_ico("src", str(FOLDER / "folder-src.ico"))
    make_folder_icon_ico("utils", str(FOLDER / "folder-utils.ico"))
    print("app.ico", (SRC / "app.ico").stat().st_size)
    for f in sorted(FOLDER.glob("*.ico")):
        print(f.name, f.stat().st_size)
