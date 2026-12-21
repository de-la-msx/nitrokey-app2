"""Maintain the Qt translation catalogs.

Pass a language code to refresh one editable catalog, or use update, check,
or release to process all catalogs. The compiled files remain in the source
tree so direct pip/Flatpak builds can use them without extra build hooks.
"""

import argparse
import ast
import re
import shutil
import string
import subprocess
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "nitrokeyapp"
UI_DIR = ROOT / "ui"
CATALOG_DIR = UI_DIR / "i18n"


def catalogs() -> list[Path]:
    paths = sorted(CATALOG_DIR.glob("nitrokey_*.ts"))
    if not paths:
        raise SystemExit("No translation catalogs found")
    return paths


def catalog_bytes(path: Path, language: str) -> bytes:
    if path.exists():
        ts = ET.parse(path).getroot()
    else:
        ts = ET.Element("TS", version="2.1", language=language, sourcelanguage="en")
    known = {
        (ctx.findtext("name"), message.findtext("source")): message
        for ctx in ts.findall("context")
        for message in ctx.findall("message")
    }

    messages: dict[str, set[str]] = {"NitrokeyApp": set()}
    ui_files = set()
    for path_py in sorted(ROOT.rglob("*.py")):
        tree = ast.parse(path_py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            if isinstance(node.func, ast.Name) and node.func.id == "tr":
                messages["NitrokeyApp"].add(ast.literal_eval(node.args[0]))
            if isinstance(node.func, ast.Attribute) and node.func.attr == "load_ui":
                if isinstance(node.args[0], ast.Constant):
                    ui_files.add(node.args[0].value)
    for ui_file in sorted(ui_files):
        ui = ET.parse(UI_DIR / ui_file)
        context = ui.findtext("class")
        if context is None:
            continue
        messages.setdefault(context, set()).update(
            node.text
            for node in ui.iter("string")
            if node.text and node.get("notr") != "true"
        )

    for context in ts.findall("context"):
        ts.remove(context)
    for name, sources in sorted(messages.items()):
        context = ET.SubElement(ts, "context")
        ET.SubElement(context, "name").text = name
        for source in sorted(sources):
            message = known.get((name, source))
            if message is None:
                message = ET.Element("message")
                ET.SubElement(message, "source").text = source
                ET.SubElement(message, "translation", type="unfinished")
            context.append(message)

    ET.indent(ts, space="    ")
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n'
        + ET.tostring(ts, encoding="unicode")
        + "\n"
    ).encode("utf-8")


def update_catalog(path: Path, language: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(catalog_bytes(path, language))


def language_code(path: Path) -> str:
    return path.stem.removeprefix("nitrokey_")


def python_fields(text: str) -> Counter:
    return Counter(
        (field, conversion, spec)
        for _, field, spec, conversion in string.Formatter().parse(text)
        if field is not None
    )


def qt_fields(text: str) -> Counter:
    return Counter(re.findall(r"(?<!%)%(?:L?[1-9][0-9]?|L?n)", text))


def checked_messages(path: Path) -> list[tuple[str, str, str]]:
    root = ET.parse(path).getroot()
    if root.get("language", "").split("_", 1)[0] != language_code(path):
        raise SystemExit(f"{path.name}: incorrect catalog language")
    if path.read_text(encoding="utf-8").encode("utf-8") != catalog_bytes(
        path, language_code(path)
    ):
        raise SystemExit(f"{path.name}: catalog is out of date; run translations-update")
    messages = []
    for context in root.findall("context"):
        name = context.findtext("name", "")
        for message in context.findall("message"):
            source = message.findtext("source", "")
            translation = message.find("translation")
            if (
                translation is None
                or translation.get("type") == "unfinished"
                or not translation.text
                or not translation.text.strip()
            ):
                raise SystemExit(f"{path.name}: missing translation for {source!r}")
            translated = translation.text
            if name == "NitrokeyApp" and python_fields(source) != python_fields(translated):
                raise SystemExit(f"{path.name}: Python placeholders differ for {source!r}")
            if qt_fields(source) != qt_fields(translated):
                raise SystemExit(f"{path.name}: Qt placeholders differ for {source!r}")
            messages.append((name, source, translated))
    return messages


def check() -> None:
    from PySide6.QtCore import QTranslator

    paths = catalogs()
    if set(CATALOG_DIR.glob("nitrokey_*.qm")) != {p.with_suffix(".qm") for p in paths}:
        raise SystemExit("Source/compiled catalog sets differ; run translations-release")
    for path in paths:
        messages = checked_messages(path)
        translator = QTranslator()
        if not translator.load(str(path.with_suffix(".qm"))):
            raise SystemExit(f"{path.name}: missing/invalid compiled catalog; run translations-release")
        for context, source, expected in messages:
            if translator.translate(context, source) != expected:
                raise SystemExit(f"{path.name}: compiled translation differs for {source!r}")
        print(f"{path.name}: {len(messages)} translations verified")


def release() -> None:
    # Validate all sources before writing any binary catalogs.
    paths = catalogs()
    for path in paths:
        checked_messages(path)
    program = shutil.which("pyside6-lrelease") or shutil.which(
        "pyside6-lrelease", path=str(Path(sys.executable).parent)
    )
    if program is None:
        raise SystemExit("pyside6-lrelease not found; install PySide6 first")
    for path in paths:
        subprocess.run(
            [program, str(path), "-nounfinished", "-qm", str(path.with_suffix(".qm"))],
            check=True,
        )
    check()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", help="update, check, release, or a language code (e.g. de)")
    args = parser.parse_args()
    if args.command == "update":
        for path in catalogs():
            update_catalog(path, language_code(path))
    elif args.command == "check":
        check()
    elif args.command == "release":
        release()
    else:
        if not re.fullmatch(r"[a-z]{2,3}", args.command):
            parser.error("Use a two- or three-letter lowercase language code")
        update_catalog(CATALOG_DIR / f"nitrokey_{args.command}.ts", args.command)
