"""Control local de la edición compartida. Nunca muestra los valores detectados."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from perfil import safe, unique

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "manifiesto.json"
FILES = {
    ".codex/hooks.json",
    ".codex/config.toml",
    ".agents/skills/cv-ats-human-audit/SKILL.md",
    ".agents/skills/cv-gap-interview/SKILL.md",
    ".agents/skills/cv-intake-evidence/SKILL.md",
    ".agents/skills/cv-interview-prep/SKILL.md",
    ".agents/skills/cv-job-research/SKILL.md",
    ".agents/skills/cv-latex-release/SKILL.md",
    ".agents/skills/cv-targeted-md/SKILL.md",
    ".gitattributes",
    ".gitignore",
    "AGENTS.md",
    "GUIA_CV.md",
    "LICENSE",
    "README.md",
    "plantillas/cv.tex.tpl",
    "scripts/cv.py",
    "scripts/perfil.py",
    "scripts/leer_cv_pdf.py",
    "scripts/ocr_windows.ps1",
    "scripts/privacidad.py",
    "tests/test_cv.py",
    "tests/test_flujo.py",
    "tests/test_ocr.py",
    "tests/test_privacidad.py",
}
CHECKS = {
    "correo": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "teléfono": r"(?<![\w-])\+?\d(?:[ ().-]*\d){9,14}(?![\w-])",
    "ruta personal": r"(?:\b[a-z]:[\\/]|/(?:home|Users)/)[^\s]+",
    "perfil público": r"(?:linkedin\.com/in|github\.com)/[\w.-]+",
    "clave": r"(?:gh[pousr]_|github_pat_|sk-|AKIA)[A-Za-z0-9_-]{14,}|-----BEGIN [^-\n]*PRIVATE KEY-----",
    "credencial": r"(?:password|token|api[_-]?key|secret)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
}


def scan(data, forbidden=()):
    if len(data) > 250_000 or b"\0" in data:
        raise ValueError("binario o tamaño inesperado")
    content = data.decode("utf-8")
    for label, pattern in CHECKS.items():
        if re.search(pattern, content, re.I):
            raise ValueError(label)
    if any(v.casefold() in content.casefold() for v in forbidden if v):
        raise ValueError("identificador privado")


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True).stdout


def fingerprint(files, forbidden):
    hashes = {}
    for name, data in files.items():
        try:
            scan(data, forbidden)
        except ValueError as exc:
            raise ValueError(f"Contenido rechazado en {name} ({exc})") from None
        hashes[name] = hashlib.sha256(data).hexdigest()
    return hashes


def local(root):
    return {name: safe(root, root / name).read_bytes() for name in FILES}


def refresh(root, forbidden=()):
    hashes = fingerprint(local(root), forbidden)
    safe(root, root / MANIFEST).write_text(
        json.dumps(hashes, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def verify(root, forbidden=()):
    index = {}
    for row in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, oid, stage = meta.split()
        if mode != b"100644" or stage != b"0":
            raise ValueError("Conflicto, enlace o modo no permitido")
        index[name.decode()] = oid.decode()
    if set(index) != FILES | {MANIFEST}:
        raise ValueError("El índice contiene rutas inesperadas o faltantes")
    tracked = {name: git(root, "cat-file", "blob", oid) for name, oid in index.items()}
    manifest = tracked.pop(MANIFEST)
    expected = json.loads(manifest.decode(), object_pairs_hook=unique)
    if fingerprint(tracked, forbidden) != expected:
        raise ValueError("El índice no coincide con las huellas revisadas")
    if local(root) != tracked or safe(root, root / MANIFEST).read_bytes() != manifest:
        raise ValueError("Hay diferencias entre archivos locales e índice")
    return len(index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--actualizar", action="store_true")
    parser.add_argument("--excluir", type=Path, help="Lista privada externa, una cadena por línea")
    args = parser.parse_args()
    try:
        forbidden = []
        if args.excluir:
            if args.excluir.resolve().is_relative_to(ROOT):
                raise ValueError("Mantén la lista fuera del proyecto")
            forbidden = [line.strip() for line in args.excluir.read_text(encoding="utf-8-sig").splitlines()]
        if args.actualizar:
            refresh(ROOT, forbidden)
            print("Huellas actualizadas. Revisa los cambios antes de preparar el índice.")
        else:
            print(f"Índice y huellas verificados para {verify(ROOT, forbidden)} archivos.")
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Control detenido. {exc if isinstance(exc, ValueError) else 'Revisa Git y las rutas.'}\n")


if __name__ == "__main__":
    main()
