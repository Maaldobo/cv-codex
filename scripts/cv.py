"""Genera versiones locales y verifica el CV antes de entregar sus archivos."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from perfil import inspect_state, safe, validate_fact, scaffold, audit_case, case_folder, session_context

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "plantillas" / "cv.tex.tpl"
LEDGER = ROOT / "privado" / "perfil" / "evidencia.json"

def check_case(path, version=False):
    base = ROOT / "privado" / "candidaturas"
    safe(ROOT, path)
    relative = path.resolve().relative_to(base.resolve())
    if len(relative.parts) != (3 if version else 2):
        raise ValueError("Usa el expediente dentro de privado/candidaturas")
    if version and (relative.parts[1] != "versiones" or not path.name.startswith("rev-")):
        raise ValueError("Versión inválida")
    folder = base / relative.parts[0]
    for name in ("cv.md", "vacante.md", "versiones"):
        safe(ROOT, folder / name)
    safe(ROOT, LEDGER)
    if inspect_state(ROOT)["estado"] == "revisar":
        raise ValueError("Revisa el perfil antes de generar documentos")
    if version:
        for name in ("cv.pdf", "cv.tex", "revision.json", "aprobacion.json",
                     "entrega/cv.pdf", "entrega/cv.tex"):
            safe(ROOT, path / name)

FACTS = re.compile(r"\s*<!--\s*facts:\s*(F\d{3,}(?:\s*,\s*F\d{3,})*)\s*-->\s*$")
LINK = re.compile(r"\[([^\[\]]+)\]\(([^()\s]+)\)")
HEADINGS = {"perfil", "perfil profesional", "experiencia", "experiencia profesional",
            "proyectos", "competencias", "habilidades", "educación", "formación",
            "idiomas", "certificaciones", "herramientas", "profile", "summary",
            "experience", "projects", "skills", "education", "languages", "certifications"}
ESCAPES = dict(zip("\\&%$#_{}~^", (r"\textbackslash{}", r"\&", r"\%", r"\$", r"\#",
                                      r"\_", r"\{", r"\}", r"\textasciitilde{}", r"\textasciicircum{}")))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def escape(text):
    return "".join(ESCAPES.get(c, c) for c in text)


def inline(line):
    parts, plain, urls = [], [], []
    start = 0
    for link in LINK.finditer(line):
        label, url = link.groups()
        parsed = urlsplit(url)
        if (parsed.scheme not in ("https", "http", "mailto", "tel")
                or (parsed.scheme in ("https", "http") and not parsed.hostname)
                or re.search(r"[\\{}^~<>\x00-\x20]", url)):
            raise ValueError("Enlace no admitido: " + url)
        parts.extend([escape(line[start:link.start()]), r"\href{" + escape(url) + "}{" + escape(label) + "}"])
        plain.extend([line[start:link.start()], label])
        urls.append(url)
        start = link.end()
    rest = line[start:]
    if "](" in LINK.sub("", line):
        raise ValueError("Enlace Markdown incompleto o con paréntesis sin codificar")
    return "".join(parts) + escape(rest), "".join(plain) + rest, urls


def render(source, template_name="default"):
    check_case(source)
    raw = source.read_bytes()
    ledger = read_json(LEDGER)
    if template_name != "default":
        raise ValueError("Plantilla no disponible")
    selected = {}
    def select_fact(key, chain=()):
        if key in chain:
            raise ValueError("Ciclo entre hechos derivados: " + key)
        if key in selected:
            return
        fact = ledger.get(key, {})
        validate_fact(key, fact)
        if (fact.get("estado") not in {"confirmado", "documentado", "derivado"}
                or fact.get("uso") != "cv"
                or not all(fact.get(k) for k in ("texto", "fuente", "procedencia", "fecha", "confirmacion"))):
            raise ValueError("Evidencia insuficiente o de uso interno: " + key)
        if fact["estado"] == "derivado":
            if not fact.get("calculo") or not isinstance(fact.get("bases"), list) or not fact["bases"]:
                raise ValueError("Falta el cálculo o los hechos de origen: " + key)
            for base in fact["bases"]:
                select_fact(base, (*chain, key))
        selected[key] = fact

    output, visible, urls = [], [], []
    name_seen = False
    for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        line = line.strip()
        refs = FACTS.search(line)
        if refs:
            for key in re.split(r"\s*,\s*", refs[1]):
                select_fact(key)
            line = line[:refs.start()].rstrip()
        elif not (line.startswith("## ") and line[3:].casefold() in HEADINGS):
            raise ValueError(f"Línea {number}: falta una referencia de evidencia válida")
        if (not line or "<!--" in line or re.search(r"^\||^!\[|^>|^#{4}|^---$|<[^>]+>|\*\*|__|\{\{|\b(?:TODO|TBD|PENDIENTE)\b", line)):
            raise ValueError(f"Línea {number}: formato fuera del subconjunto de CV o dato pendiente")
        command = None
        for prefix, cmd in (("### ", "cvrole"), ("## ", "cvsection"), ("# ", "cvname"), ("- ", "cvitem")):
            if line.startswith(prefix):
                command, line = cmd, line[len(prefix):].strip()
                break
        if not line or (not name_seen and command != "cvname") or (name_seen and command == "cvname"):
            raise ValueError("El CV debe empezar con un solo título de nivel 1")
        name_seen |= command == "cvname"
        latex, text, links = inline(line)
        visible.append(text)
        urls.extend(links)
        output.append("\\" + command + "{" + latex + "}" if command else latex + r"\par")
    if not name_seen or len(visible) < 2:
        raise ValueError("Falta contenido del CV")
    template = TEMPLATE
    tex = template.read_text(encoding="utf-8").replace("%%CONTENIDO%%", "\n".join(output))
    signature = {"markdown": digest(raw), "tex": digest(tex.encode()),
                 "evidencia": digest(json.dumps(selected, ensure_ascii=False, sort_keys=True).encode()),
                 "vacante": digest((source.parent / "vacante.md").read_bytes())}
    return tex, visible, urls, signature


def normalized(text):
    value = unicodedata.normalize("NFKC", text).replace("•", " ").replace("\u00ad", "")
    return " ".join(value.split())


def check_pdf(pdf, lines, urls, max_pages):
    from pypdf import PdfReader
    reader = PdfReader(pdf)
    pages = [page.extract_text() or "" for page in reader.pages]
    if not 1 <= len(pages) <= max_pages or any(not page.strip() for page in pages):
        raise ValueError(f"Extensión o página vacía: {len(pages)} páginas")
    if normalized(" ".join(lines)) != normalized(" ".join(pages)):
        raise ValueError("El texto extraído del PDF difiere del Markdown o cambió de orden")
    destinations = set()
    for page in reader.pages:
        for annotation in page.get("/Annots", []):
            action = annotation.get_object().get("/A")
            if action:
                destinations.add(str(action.get_object().get("/URI", "")))
    if not set(urls) <= destinations:
        raise ValueError("No se conservaron todos los destinos de los enlaces")
    return len(pages)


# Solo errores de transporte. Un error de LaTeX no mejora al repetirlo.
DOWNLOAD_ERROR = re.compile(
    rb"couldn't get it from the internet|error sending request|failed to download|"
    rb"connection (?:reset|refused|timed out)|dns error|temporary failure in name resolution|"
    rb"operation timed out|(?:http|status)[^\r\n]{0,24}\b(?:429|50[0234])\b", re.I)


def compile_pdf(cmd, version, report):
    pdf = version / "cv.pdf"
    report["compilacion"] = "fallido"
    log = version / "compilacion.log"
    for attempt in range(1, 4):
        report["intentos"] = attempt
        try:
            result = subprocess.run(cmd, cwd=version, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=180)
        except subprocess.TimeoutExpired as exc:
            with log.open("ab") as stream:
                stream.write((exc.stdout or b"") + b"\nTimeout\n")
            raise ValueError("El motor superó 180 s. Consulta compilacion.log") from exc
        with log.open("ab") as stream:
            stream.write(f"\n--- intento {attempt} ---\n".encode() + result.stdout)
        if result.returncode == 0 and pdf.is_file():
            report["compilacion"] = "aprobado"
            return pdf
        if cmd[0] != "tectonic" or "--only-cached" in cmd or not DOWNLOAD_ERROR.search(result.stdout):
            raise ValueError("Error del motor. Consulta compilacion.log")
        if attempt == 3:
            raise ValueError("Tectonic no pudo descargar recursos en tres intentos. Comprueba la red "
                             "y el permiso de descarga o usa --motor pdflatex si está instalado. "
                             "Se conserva cv.tex. Consulta compilacion.log")
        if pdf.exists():
            pdf.unlink()  # No aceptar una salida parcial del intento anterior.
        time.sleep(attempt)


def cached_template():
    """Prueba la plantilla sin leer el perfil ni crear versiones."""
    sample = r"\cvname{CV}\cvsection{Perfil}\cvrole{Texto}\cvitem{Prueba}"
    tex = TEMPLATE.read_text(encoding="utf-8").replace("%%CONTENIDO%%", sample)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "cv.tex").write_bytes(tex.encode())
        try:
            probe = subprocess.run(["tectonic", "--untrusted", "--only-cached", "cv.tex"],
                                   cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   timeout=45)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("La prueba de recursos superó 45 s") from exc
        return probe.returncode == 0 and (folder / "cv.pdf").is_file()


def engine_status():
    if not shutil.which("tectonic"):
        return "Tectonic no disponible. Comprueba pdfLaTeX o usa --solo-tex."
    if cached_template():
        return "Plantilla disponible en la caché de Tectonic."
    return ("Plantilla no disponible en la caché actual. Comprueba la instalación y usa "
            "preparar en un entorno con permisos para descargar recursos o con otro motor.")


def prepare(args):
    source = args.markdown.absolute()
    if source.name != "cv.md" or args.max_paginas < 1:
        raise ValueError("Usa el cv.md del expediente y un máximo positivo de páginas")
    template_name = getattr(args, "plantilla", "default")
    tex, lines, urls, signature = render(source, template_name)
    engine = args.motor or next((name for name in ("tectonic", "pdflatex") if shutil.which(name)), None)
    offline = os.environ.get("CODEX_SANDBOX_NETWORK_DISABLED") == "1"
    if not args.solo_tex and engine == "tectonic" and shutil.which(engine) and offline:
        if not cached_template():
            raise ValueError("Sin recursos de Tectonic en esta caché y sin red. Antes de crear una versión, "
                             "solicita permiso para preparar con acceso a recursos o usa --solo-tex.")
    versions = source.parent / "versiones"
    versions.mkdir(exist_ok=True)
    version = Path(tempfile.mkdtemp(prefix="rev-", dir=versions))
    path = version / "cv.tex"
    path.write_bytes(tex.encode())
    report = {"huellas": signature, "max_paginas": args.max_paginas, "plantilla": template_name,
              "compilacion": "no_ejecutado", "extraccion": "no_ejecutado", "visual": "pendiente"}
    report_path = version / "revision.json"
    write_json(report_path, report)
    print(version, flush=True)
    if args.solo_tex:
        return
    if not engine or not shutil.which(engine):
        raise ValueError("Compilación no ejecutada. El .tex está disponible")
    cmd = ([engine, "--untrusted", "--keep-logs", "cv.tex"] if engine == "tectonic" else
           [engine, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "cv.tex"])
    if engine == "tectonic" and offline:
        cmd.insert(1, "--only-cached")
    report["motor"] = engine
    try:
        pdf = compile_pdf(cmd, version, report)
        report["huellas"]["pdf"] = digest(pdf.read_bytes())
        report["extraccion"] = "fallido"
        try:
            report["paginas"] = check_pdf(pdf, lines, urls, args.max_paginas)
        except ModuleNotFoundError:
            report["extraccion"] = "no_ejecutado"
            raise ValueError("Se generó el PDF. Instala pypdf en este Python para verificarlo")
        report["extraccion"] = "aprobado"
    finally:
        write_json(report_path, report)


def verified_version(version):
    check_case(version, version=True)
    version = version.resolve()
    source = version.parent.parent / "cv.md"
    report = read_json(version / "revision.json")
    tex, lines, urls, signature = render(source, report.get("plantilla", "default"))
    consent = read_json(version / "aprobacion.json")
    pdf = (version / "cv.pdf").read_bytes()
    signature["pdf"] = digest(pdf)
    if (signature != report["huellas"] or signature != consent.get("huellas")
            or (version / "cv.tex").read_bytes() != tex.encode()):
        raise ValueError("Cambió la fuente, evidencia, vacante o archivo revisado")
    if (consent.get("version") != version.name or consent.get("decision") != "aprobado"
            or consent.get("visual") != "aprobado" or consent.get("editorial") != "aprobado"
            or not all(isinstance(consent.get(k), str) and consent[k].strip() for k in ("respuesta", "referencia", "fecha"))):
        raise ValueError("Falta el registro de revisión y aprobación de esta versión")
    if any(report.get(k) != "aprobado" for k in ("compilacion", "extraccion")):
        raise ValueError("Revisión técnica incompleta")
    check_pdf(version / "cv.pdf", lines, urls, report["max_paginas"])
    return pdf, tex.encode(), consent


def check_delivery(destination, pdf, tex):
    if ({p.name for p in destination.iterdir()} != {"cv.pdf", "cv.tex"}
            or (destination / "cv.pdf").read_bytes() != pdf
            or (destination / "cv.tex").read_bytes() != tex):
        raise ValueError("Existe una entrega con contenido diferente")


def release(args):
    version = args.version
    pdf, tex, _ = verified_version(version)
    destination = version.resolve() / "entrega"
    if destination.exists():
        check_delivery(destination, pdf, tex)
        print(destination)
        return
    with tempfile.TemporaryDirectory(dir=version) as staging:
        ready = Path(staging) / "entrega"
        ready.mkdir()
        (ready / "cv.pdf").write_bytes(pdf)
        (ready / "cv.tex").write_bytes(tex)
        ready.rename(destination)
    print(destination)


def review_status(slug):
    audit_case(ROOT, slug)
    print("Estructura del expediente completa.")
    versions = safe(ROOT, case_folder(ROOT, slug) / "versiones")
    folders = sorted(versions.glob("rev-*")) if versions.is_dir() else []
    if not folders:
        print("Sin versiones de CV para revisar.")
    for folder in folders:
        check_case(folder, version=True)
        if not (folder / "aprobacion.json").exists():
            status = "Sin aprobación registrada."
        else:
            try:
                pdf, tex, consent = verified_version(folder)
                status = ("Aprobación simulada vigente." if consent.get("simulada")
                          else "Aprobación registrada vigente.")
                delivery = folder / "entrega"
                if delivery.exists():
                    check_delivery(delivery, pdf, tex)
                    status += " Entrega local verificada."
            except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError):
                status = "No se pudo validar la aprobación o la entrega. Revisa esta versión."
        print(folder.name, status)


# En SQLite las comillas duplicadas escapan el delimitador. No tocar datos
# textuales, identificadores entre comillas ni comentarios de la consulta.
SQL_TOKEN = re.compile(
    r"""--[^\n]*|/\*.*?(?:\*/|\Z)|'(?:''|[^'])*(?:'|\Z)|"(?:""|[^"])*(?:"|\Z)"""
    r"|\x60(?:\x60\x60|[^\x60])*(?:\x60|\Z)|\[[^\]]*(?:\]|\Z)"
    r"|(?P<op>&(?:lt|gt|#0*6[02]|#x0*3[ce]);)", re.I | re.S)


def sql_operators(text):
    def convert(match):
        op = match["op"]
        if not op:
            return match[0]
        return "<" if op.lower().endswith(("lt;", "60;", "3c;")) else ">"
    return SQL_TOKEN.sub(convert, text)


def save_sql(slug, source, target):
    folder = case_folder(ROOT, slug)
    for name in (source, target):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+\.sql", name):
            raise ValueError("Usa nombres .sql simples del expediente")
    raw = safe(ROOT, folder / source).read_bytes().decode("utf-8")
    result = sql_operators(raw)
    output = safe(ROOT, folder / target)
    with output.open("xb") as stream:
        stream.write(result.encode("utf-8"))
    print("Operadores restaurados." if result != raw else "Sin cambios en los operadores.")


def start(root, task, use_codex):
    result = inspect_state(root, task)
    summary = json.dumps(result, ensure_ascii=True)
    print(summary, flush=True)
    if result["estado"] == "revisar":
        return 2
    if not use_codex:
        return 0
    cli = shutil.which("codex")
    if not cli:
        raise ValueError("Codex CLI no está disponible. Usa el resumen anterior en tu conversación.")
    # El proceso local ya hizo el diagnóstico. Esta consulta no requiere leer el perfil.
    request = (
        "CV_ESTADO_INICIAL " + summary + "\n"
        "Solo orienta el primer paso de esta tarea con el diagnóstico ya calculado. "
        "Responde en español, indica primero el estado literal. No uses herramientas, "
        "no leas archivos, no repitas el diagnóstico y no realices búsquedas. "
        "Si está en blanco, ofrece adjuntar CV, pegar texto o conversar. "
        "Haz hasta cuatro preguntas, solo por los campos faltantes para esta tarea. "
        "Si hay una entrada pendiente, pide procesarla primero. Si está listo, "
        "explica el siguiente paso sin pedir los datos ya presentes."
    )
    args = [cli, "exec", "--ephemeral", "--no-subagents", "--sandbox", "read-only",
            "--skip-git-repo-check", "-"]
    result = subprocess.run(args, cwd=root, input=request.encode("utf-8"))
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="accion", required=True)
    commands.add_parser("recursos", help="Probar la caché de Tectonic sin datos de perfil")
    build = commands.add_parser("preparar")
    build.add_argument("markdown", type=Path)
    build.add_argument("--solo-tex", action="store_true")
    build.add_argument("--motor", choices=["tectonic", "pdflatex"])
    state = commands.add_parser("estado", help="Diagnóstico sin datos personales")
    mode = state.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true")
    mode.add_argument("--sesion", action="store_true", help="Contexto inicial de solo lectura")
    start_cmd = commands.add_parser("iniciar", help="Diagnóstico previo a una sesión restringida")
    start_cmd.add_argument("--codex", action="store_true", help="Solicitar orientación a Codex CLI")
    for cmd in (state, start_cmd):
        cmd.add_argument("--tarea", choices=["perfil", "buscar", "comparar", "cv"], default="perfil")
    for action in ("expediente", "revisar"):
        command = commands.add_parser(action)
        command.add_argument("id", help="empresa-puesto-portal-id en minúsculas")
    sql = commands.add_parser("normalizar-sql", help="Restaura comparadores de SQLite en una copia")
    sql.add_argument("id")
    sql.add_argument("entrada")
    sql.add_argument("salida")
    build.add_argument("--max-paginas", default=2, type=int)
    publish = commands.add_parser("entregar")
    publish.add_argument("version", type=Path)
    args = parser.parse_args()
    try:
        if args.accion == "recursos":
            print(engine_status())
            return 0
        if args.accion == "iniciar":
            return start(ROOT, args.tarea, args.codex)
        if args.accion == "estado":
            if args.sesion:
                print(json.dumps(session_context(ROOT), ensure_ascii=True))
                return 0
            result = inspect_state(ROOT, args.tarea)
            print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2))
            if result["estado"] == "revisar":
                return 2
        elif args.accion == "expediente":
            print(scaffold(ROOT, args.id))
        elif args.accion == "revisar":
            review_status(args.id)
        elif args.accion == "normalizar-sql":
            save_sql(args.id, args.entrada, args.salida)
        else:
            (prepare if args.accion == "preparar" else release)(args)
    except (OSError, ValueError, KeyError, ImportError) as err:
        parser.exit(1, f"{err}\n")


if __name__ == "__main__":
    sys.exit(main())
