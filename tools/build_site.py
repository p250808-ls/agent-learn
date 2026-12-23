"""建置網站：從教材和完成版產生 site/data/course.json 和 site/downloads/*.zip。

用法：python tools/build_site.py
Cloudflare 部署前會自動執行（見 wrangler.jsonc 的 build）。產生的檔案不放進 Git，每次都從原始檔重新產生，
所以教材或完成版改了，網站就跟著改，不會有兩份內容對不上。只用 Python 內建模組。
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.content import THEMES, load_course, pack_files, restart_files  # noqa: E402

SITE = ROOT / "site"


def _zip(target: Path, files: list[tuple[str, Path]]) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in files:
            archive.write(path, name)


def main() -> None:
    course = load_course(ROOT)
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    downloads = SITE / "downloads"
    downloads.mkdir(parents=True, exist_ok=True)

    levels = {}
    for number, level in course.levels.items():
        data = level.to_dict()
        for step in data["steps"]:
            if step["file"]:
                step["code"] = {theme: course.code(theme, number, step["number"]) for theme in THEMES}
        data["lost"] = course.lost_options(number)
        if number > 1:
            data["restart"] = {}
            for theme, folder in THEMES.items():
                name = f"{folder}-level{number - 1}.zip"
                _zip(downloads / name, restart_files(ROOT, theme, number))
                data["restart"][theme] = f"downloads/{name}"
        levels[number] = data

    _zip(downloads / "agent-lab.zip", pack_files(ROOT))
    data = {"themes": list(THEMES), "titles": course.titles, "levels": levels, "pack": "downloads/agent-lab.zip"}
    (SITE / "data" / "course.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"網站資料已產生：{len(levels)} 關、{len(list(downloads.glob('*.zip')))} 個下載檔")


if __name__ == "__main__":
    main()
