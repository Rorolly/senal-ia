"""Install and run Engram with memory scoped to this workspace."""

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "engram"
PROJECT = "senal-ia"
VERSION = "3.7.2"
RELEASE = f"https://github.com/Gentleman-Programming/engram/releases/download/v{VERSION}"
CHECKSUMS = {
    ("linux", "amd64"): "8db9d5db1c1574b8b830aac4ffbe86c024014aed6b9a3f0406ac3361a152cdf0",
    ("linux", "arm64"): "cdbbcb68d3e842d3e52e27edccef55e6fe98ce3cdbc90cd79894323b029efb50",
    ("darwin", "amd64"): "d35623443a5d85e8f78338cda5d0bb73b2f7ec6217a57e4abb71904a3e0d6287",
    ("darwin", "arm64"): "f96e08db8f47ca49ebc034eba30e468db81eb56df98f9bf21a73366b510695e4",
    ("windows", "amd64"): "515a716ce966202058d4b9f310626fde72583cfc64ccefbf0dcc81456260089c",
    ("windows", "arm64"): "01e4f5dab2f941cf810d1373e7c6998c014499bee9c2d5783e34da94c70ac7f2",
}
BINARY_NAME = "engram.exe" if os.name == "nt" else "engram"
BINARY = WORK / "bin" / BINARY_NAME


def install():
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(machine)
    digest = CHECKSUMS.get((system, arch))
    if not digest:
        raise ValueError(f"No hay binario verificado para {system}/{machine}.")
    extension = "zip" if system == "windows" else "tar.gz"
    filename = f"engram_{VERSION}_{system}_{arch}.{extension}"
    BINARY.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BINARY.parent) as directory:
        staging = Path(directory)
        archive = staging / filename
        with urlopen(f"{RELEASE}/{filename}", timeout=30) as response, archive.open("wb") as out:
            shutil.copyfileobj(response, out)
        with archive.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != digest:
                raise ValueError("El SHA-256 del binario descargado no coincide con el de la versión oficial.")
        candidate = staging / BINARY_NAME
        with candidate.open("wb") as out:
            if extension == "zip":
                with ZipFile(archive) as bundle, bundle.open(BINARY_NAME) as source:
                    shutil.copyfileobj(source, out)
            else:
                with tarfile.open(archive, "r:gz") as bundle:
                    member = bundle.getmember(BINARY_NAME)
                    if not member.isfile():
                        raise ValueError("El archivo de Engram no contiene un binario regular.")
                    with bundle.extractfile(member) as source:
                        shutil.copyfileobj(source, out)
        if os.name != "nt":
            candidate.chmod(0o700)
        candidate.replace(BINARY)
    print(f"Engram {VERSION} instalado en {BINARY}")


def environment():
    env = {name: value for name, value in os.environ.items() if not name.startswith("ENGRAM_")}
    env.update(ENGRAM_DATA_DIR=str(WORK / "memory"), ENGRAM_PROJECT=PROJECT, ENGRAM_NO_UPDATE_CHECK="1")
    return env


def main(args):
    if not args:
        print("Usa: python scripts/engram.py install | context | search <consulta> | save <título> <nota> | codex [args]")
        return 0
    if args == ["install"]:
        install()
        return 0
    if not BINARY.is_file():
        raise ValueError("Instala Engram con: python scripts/engram.py install")
    env = environment()
    if args[0] == "codex":
        config = {
            "command": sys.executable,
            "args": [str(Path(__file__).resolve()), "mcp", "--tools=agent"],
            "cwd": str(ROOT),
        }
        overrides = [arg for key, value in config.items()
                     for arg in ("-c", f"mcp_servers.engram.{key}={json.dumps(value, ensure_ascii=False)}")]
        return subprocess.call(["codex", *overrides, *args[1:]], cwd=ROOT, env=env)
    return subprocess.call([str(BINARY), *args], cwd=ROOT, env=env)


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        print(f"Engram: {exc}", file=sys.stderr)
        raise SystemExit(1)
