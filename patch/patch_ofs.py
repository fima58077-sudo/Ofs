#!/usr/bin/env python3
"""
Патч OFS поверх апстрима LiveContainer.
Работает в клонированной копии LiveContainer (путь передаётся первым аргументом).
Меняет только оформление: имя, иконку, акцентный цвет и (опционально) несколько строк.
Ядро (загрузчик, подпись, TweakLoader) не трогает.
"""
import sys, os, re, json, plistlib, glob

if len(sys.argv) < 2:
    print("Использование: patch_ofs.py <путь-к-клону-LiveContainer>")
    sys.exit(1)

ROOT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
MISSING = []


def find_one(patterns):
    """Ищет файл по списку возможных путей/масок относительно ROOT. Нужен список путей,
    потому что апстрим может переименовать папку между версиями."""
    for pat in patterns:
        hits = glob.glob(os.path.join(ROOT, pat), recursive=True)
        if hits:
            return hits[0]
    return None


def warn_missing(label, patterns):
    MISSING.append(f"{label}: не найден ни один из путей {patterns}")


# ---------- 1) Имя приложения во всех Info.plist (host + расширения) ----------
plists = glob.glob(os.path.join(ROOT, "**/Info.plist"), recursive=True)
changed_plists = 0
for p in plists:
    try:
        with open(p, "rb") as f:
            data = plistlib.load(f)
    except Exception:
        continue
    touched = False
    if data.get("CFBundleDisplayName", "").strip().lower() in ("livecontainer", "lc", ""):
        data["CFBundleDisplayName"] = "OFS"
        touched = True
    if data.get("CFBundleName", "").strip().lower() in ("livecontainer", "lc", ""):
        data["CFBundleName"] = "OFS"
        touched = True
    if touched:
        with open(p, "wb") as f:
            plistlib.dump(data, f)
        changed_plists += 1
print(f"[OFS] Info.plist изменено: {changed_plists}")
if changed_plists == 0:
    warn_missing("CFBundleDisplayName", ["**/Info.plist"])

# ---------- 2) Акцентный цвет (AccentColor.colorset/Contents.json) ----------
accent = find_one([
    "**/AccentColor.colorset/Contents.json",
    "**/Assets.xcassets/AccentColor.colorset/Contents.json",
])
if accent:
    blue = {
        "colors": [
            {
                "color": {
                    "color-space": "srgb",
                    "components": {"red": "0x3E", "green": "0x7B", "blue": "0xFA", "alpha": "1.000"},
                },
                "idiom": "universal",
            },
            {
                "color": {
                    "color-space": "srgb",
                    "components": {"red": "0x3E", "green": "0x7B", "blue": "0xFA", "alpha": "1.000"},
                },
                "idiom": "universal",
                "appearances": [{"appearance": "luminosity", "value": "dark"}],
            },
        ],
        "info": {"author": "xcode", "version": 1},
    }
    with open(accent, "w", encoding="utf-8") as f:
        json.dump(blue, f, indent=2)
    print(f"[OFS] Акцентный цвет обновлён: {accent}")
else:
    warn_missing("AccentColor", ["**/AccentColor.colorset/Contents.json"])

# ---------- 3) Иконка приложения (AppIcon.appiconset) ----------
iconset = find_one([
    "**/AppIcon.appiconset",
    "**/Assets.xcassets/AppIcon.appiconset",
])
src_icon = os.path.join(HERE, "icon", "ofs_icon_1024.png")
if iconset and os.path.isfile(src_icon):
    contents_path = os.path.join(iconset, "Contents.json")
    try:
        with open(contents_path, encoding="utf-8") as f:
            contents = json.load(f)
    except Exception:
        contents = {"images": [], "info": {"author": "xcode", "version": 1}}
    import shutil
    replaced = 0
    for img in contents.get("images", []):
        fn = img.get("filename")
        if not fn:
            fn = f"ofs-{img.get('idiom','universal')}-{img.get('size','').replace('x','_')}@{img.get('scale','1x')}.png"
            img["filename"] = fn
        shutil.copyfile(src_icon, os.path.join(iconset, fn))
        replaced += 1
    if not contents.get("images"):
        contents["images"] = [{"filename": "ofs-1024.png", "idiom": "universal", "platform": "ios", "size": "1024x1024"}]
        shutil.copyfile(src_icon, os.path.join(iconset, "ofs-1024.png"))
        replaced = 1
    with open(contents_path, "w", encoding="utf-8") as f:
        json.dump(contents, f, indent=2)
    print(f"[OFS] Иконка заменена в {replaced} слотах: {iconset}")
else:
    warn_missing("AppIcon.appiconset", ["**/AppIcon.appiconset"])

# ---------- 4) Необязательные замены строк ----------
rules = {}
try:
    with open(os.path.join(HERE, "strings.json"), encoding="utf-8") as f:
        rules = json.load(f).get("replacements", {})
except Exception:
    pass
if rules:
    xcstrings = glob.glob(os.path.join(ROOT, "**/*.xcstrings"), recursive=True)
    total = 0
    for path in xcstrings:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except Exception:
            continue
        new_text = text
        for old, new in rules.items():
            if old in new_text:
                new_text = new_text.replace(old, new)
        if new_text != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)
            total += 1
    print(f"[OFS] Строковых файлов изменено: {total}")

# ---------- Итог ----------
if MISSING:
    print("\n[OFS] ВНИМАНИЕ: не найдены некоторые файлы (апстрим мог поменять структуру):")
    for m in MISSING:
        print("  - " + m)
    print("Сборка продолжится, но часть оформления может остаться от апстрима.")
else:
    print("\n[OFS] Патч применён полностью.")
