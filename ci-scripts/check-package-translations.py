"""Verify that built wheels and source archives include the translation catalogs."""

import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIR = ROOT / "nitrokeyapp" / "ui" / "i18n"


def main() -> None:
    paths = sorted(CATALOG_DIR.glob("nitrokey_*.qm"))
    if not paths:
        raise SystemExit("No compiled catalogs to verify")
    expected = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in paths}
    wheels = sorted((ROOT / "dist").glob("*.whl"))
    sdists = sorted((ROOT / "dist").glob("*.tar.gz"))
    if not wheels or not sdists:
        raise SystemExit("Build both a wheel and an sdist first (poetry build)")
    for file in wheels:
        with zipfile.ZipFile(file) as archive:
            for name, content in expected.items():
                if archive.read(name) != content:
                    raise SystemExit(f"{file.name}: incorrect catalog {name}")
        print(f"{file.name}: {len(expected)} compiled catalogs verified")
    for file in sdists:
        with tarfile.open(file) as archive:
            for name, content in expected.items():
                matching = [member for member in archive.getmembers() if member.name.endswith("/" + name)]
                if len(matching) != 1:
                    raise SystemExit(f"{file.name}: missing or duplicate catalog {name}")
                member = archive.extractfile(matching[0])
                if member is None or member.read() != content:
                    raise SystemExit(f"{file.name}: incorrect catalog {name}")
        print(f"{file.name}: {len(expected)} compiled catalogs verified")


if __name__ == "__main__":
    main()
