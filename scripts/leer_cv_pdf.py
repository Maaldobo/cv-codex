"""Lee un CV PDF por página y usa OCR local cuando falta una capa de texto útil."""
import argparse
import base64
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL_TIMEOUT = 45
OCR_HELPER = Path(__file__).with_name("ocr_windows.ps1")
LANGUAGES = {"es": "spa", "en": "eng"}


def run_tool(command, *, env=None):
    result = subprocess.run(command, env=env, capture_output=True, check=True, timeout=TOOL_TIMEOUT)
    return result.stdout.decode("utf-8", errors="replace").strip()


def needs_ocr(text, page):
    # Un número de página o un encabezado corto puede acompañar un escaneo.
    words = re.findall(r"[^\W\d_]{2,}", text)
    return not text.strip() or (len(words) < 5 and bool(page.images))


def recognize(image, language):
    system_root = os.environ.get("SystemRoot")
    if sys.platform == "win32" and system_root:
        windows_shell = (Path(system_root) / "System32" /
                         "WindowsPowerShell" / "v1.0" / "powershell.exe")
        try:
            # Ejecuta el comando fijo. La ruta y el idioma llegan como datos, nunca como código.
            command = OCR_HELPER.read_text(encoding="utf-8")
            encoded = base64.b64encode(command.encode("utf-16-le")).decode("ascii")
            env = {**os.environ, "CV_OCR_IMAGE": str(image), "CV_OCR_LANGUAGE": language}
            response = run_tool([str(windows_shell), "-NoProfile", "-NonInteractive",
                                 "-EncodedCommand", encoded], env=env)
            result = json.loads(response)
            if result["texto"].strip():
                return "ocr_windows", result["idioma"], result["texto"].strip()
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            pass
    tesseract = shutil.which("tesseract")
    if tesseract:
        try:
            text = run_tool([tesseract, str(image), "stdout", "-l", LANGUAGES[language]])
            if text:
                return "ocr_tesseract", language, text
        except (OSError, subprocess.SubprocessError):
            pass
    return None


def scan_page(renderer, pdf, number, directory, language):
    if not renderer:
        return {"problema": "pdftoppm_no_disponible"}
    image = directory / "pagina.png"
    try:
        # Limita las dimensiones del bitmap, incluso con páginas de tamaño atípico.
        run_tool([renderer, "-f", str(number), "-l", str(number), "-singlefile",
                  "-scale-to", "2600", "-gray", "-png", str(pdf), str(image.with_suffix(""))])
        result = recognize(image, language)
    except (OSError, subprocess.SubprocessError):
        return {"problema": "renderizado_fallido"}
    finally:
        image.unlink(missing_ok=True)
    if result is None:
        return {"problema": "ocr_sin_texto_o_sin_motor_para_el_idioma"}
    method, recognized_language, text = result
    return {"metodo": method, "idioma": recognized_language, "texto": text}


def read_pdf(pdf, language):
    from pypdf import PdfReader

    renderer = shutil.which("pdftoppm")
    pages = []
    with pdf.open("rb") as stream, tempfile.TemporaryDirectory(prefix="cv-ocr-") as temp:
        reader = PdfReader(stream)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("El PDF tiene contraseña. Aporta una copia que se pueda leer.")
        for number, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").strip()
            if needs_ocr(text, page):
                data = scan_page(renderer, pdf, number, Path(temp), language)
                data.setdefault("metodo", "no_leida")
                data.setdefault("texto", text)
            else:
                data = {"metodo": "capa_texto", "texto": text}
            pages.append({"pagina": number, **data})
    return {"completo": bool(pages) and all(page["metodo"] != "no_leida" for page in pages),
            "paginas": pages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="Ruta del PDF adjunto")
    parser.add_argument("--idioma", choices=LANGUAGES, default="es", help="Idioma del OCR")
    args = parser.parse_args()
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    try:
        from pypdf.errors import PyPdfError
    except ImportError:
        parser.exit(2, "Se requiere el paquete local pypdf para leer el PDF.\n")
    try:
        pdf = args.pdf.resolve(strict=True)
        if not pdf.is_file():
            parser.exit(2, "La ruta del PDF adjunto no corresponde a un archivo.\n")
        result = read_pdf(pdf, args.idioma)
    except (OSError, PyPdfError):
        parser.exit(2, "No se pudo abrir o leer el PDF adjunto.\n")
    except ValueError:
        parser.exit(2, "El PDF tiene contraseña o un formato que no se pudo leer.\n")
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
