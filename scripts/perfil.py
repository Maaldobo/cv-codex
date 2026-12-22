"""Estado del perfil y estructura de candidaturas. Biblioteca estándar."""
import json
import re
import stat
from pathlib import Path

FACT_FIELDS = ("texto", "fuente", "procedencia", "fecha", "confirmacion")
STATES = {"confirmado", "documentado", "derivado", "pendiente", "conflicto", "descartado"}
PREFS = {"puestos", "zona", "modalidad", "idiomas", "indispensables", "deseables",
         "omitir", "intereses", "habilidades", "alternativas", "idioma_cv"}
HEADERS = {
    "vacante.md": ["Origen y fecha", "Puesto y condiciones", "Requisitos"],
    "revision.md": ["Evidencia y brechas", "Decisiones editoriales"],
    "entrevistas.md": ["Presentación", "Recursos humanos", "Historias STAR",
                       "Entrevista del puesto", "Preguntas para la empresa"],
    "pruebas.md": ["Caso práctico", "Tiempo y entregable", "Rúbrica", "Solución orientativa",
                   "Práctica de mejora"],
}


def safe(root, path):
    """Rechaza salidas del árbol, enlaces, uniones y archivos con vínculos duros."""
    base = root.resolve()
    path = Path(path).absolute()
    relative = path.relative_to(base)
    if ".." in relative.parts:
        raise ValueError("Ruta no permitida")
    current = base
    for part in relative.parts:
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            break
        if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024
                or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1)):
            raise ValueError("Enlace o ruta redirigida")
    path.resolve().relative_to(base)
    return path


def filled(value):
    if isinstance(value, list):
        return any(filled(v) for v in value)
    if not isinstance(value, str):
        return False
    text = value.strip().casefold()
    return bool(text) and not re.fullmatch(
        r"pendiente|por definir|tbd|todo|n/a|-+|\{\{.*?\}\}|\[.*?\]|<.*?>", text)


def validate_fact(key, fact):
    if (not re.fullmatch(r"F\d{3,}", key) or not isinstance(fact, dict)
            or fact.get("estado") not in STATES or fact.get("uso") not in ("interno", "cv")
            or not all(isinstance(fact.get(k), str) and filled(fact[k]) for k in FACT_FIELDS)):
        raise ValueError("Hecho incompleto o inválido")
    if fact["estado"] == "derivado" and (
            not isinstance(fact.get("bases"), list) or not fact["bases"]
            or not all(isinstance(k, str) for k in fact["bases"])
            or not isinstance(fact.get("calculo"), str) or not filled(fact["calculo"])):
        raise ValueError("Derivación incompleta")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Clave duplicada")
    return result


def present(path):
    """Solo la ausencia real es un perfil vacío, incluso en Python 3.14."""
    try:
        path.stat()
    except FileNotFoundError:
        return False
    return True


def load_object(root, path):
    safe(root, path)
    if not present(path):
        return {}
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("Se esperaba un objeto JSON")
    return data


def inspect_state(root, task="perfil", *, all_tasks=False):
    home = root / "privado"
    folder = home / "perfil"
    source = home / "entradas"
    issue = "perfil"
    try:
        safe(root, folder)
        if present(folder) and any(p.name not in {"preferencias.json", "evidencia.json",
                "respuestas.md"} for p in folder.iterdir()):
            raise ValueError("Perfil adicional o archivo sin identificar")
        issue = "preferencias"
        prefs = load_object(root, folder / "preferencias.json")
        if prefs.get("version", 1) != 1 or type(prefs.get("version", 1)) is not int:
            raise ValueError("Versión incompatible")
        for k, v in prefs.items():
            if k == "version":
                continue
            if k not in PREFS or not (isinstance(v, str) or
                    isinstance(v, list) and all(isinstance(s, str) for s in v)):
                raise ValueError("Preferencia inválida")
        issue = "evidencia"
        facts = load_object(root, folder / "evidencia.json")
        for key, fact in facts.items():
            validate_fact(key, fact)
        verified = {}

        def allowed(key, stack):
            if key in stack or key not in facts:
                raise ValueError("Referencia circular o ausente")
            if key in verified:
                return verified[key]
            f = facts[key]
            deps = [allowed(dep, stack | {key}) for dep in f["bases"]] if f["estado"] == "derivado" else []
            verified[key] = (f["uso"] == "cv" and f["estado"] in
                             {"confirmado", "documentado", "derivado"} and all(deps))
            return verified[key]

        for key in facts:
            allowed(key, set())
        issue = "respuestas"
        answers = safe(root, folder / "respuestas.md")
        answered = present(answers) and any(filled(line) for line in
            answers.read_text(encoding="utf-8-sig").splitlines() if not line.lstrip().startswith("#"))
        issue = "entradas"
        safe(root, source)
        pending = []
        if present(source):
            for item in source.iterdir():
                safe(root, item)
                if item.name == "procesadas" and item.is_dir():
                    continue
                if not item.is_file():
                    raise ValueError("Entradas ambiguas")
                pending.append(item)
        if len(pending) > 1:
            raise ValueError("Selecciona la fuente correcta")
        useful = {k for k in PREFS if filled(prefs.get(k))}
        background = bool({"habilidades", "intereses"} & useful or any(
            f["estado"] not in {"conflicto", "descartado"} and
            f.get("tipo") not in ("identidad", "contacto") for f in facts.values()))
        public = any(verified[k] and f.get("tipo") not in ("identidad", "contacto")
                     for k, f in facts.items())
        missing = {
            "perfil": [] if background else ["antecedentes"],
            "buscar": sorted({"puestos", "zona"} - useful),
            "comparar": [] if background else ["antecedentes"],
            "cv": [] if public else ["hechos_autorizados"],
        }
        ready = [k for k, v in missing.items() if not v]
        if pending:
            state = "pendiente_de_leer"
            ready = []
        elif not (facts or useful or answered):
            state = "en_blanco"
        else:
            state = "listo" if task in ready else "parcial"
        if all_tasks:
            return {"estado": "con_datos" if state in {"listo", "parcial"} else state,
                    "disponible": ready, "faltan_por_tarea": missing}
        return {"estado": state, "tarea": task, "disponible": ready, "faltan": missing[task]}
    except (OSError, ValueError, TypeError, RecursionError):
        return {"estado": "revisar", "area": issue, "disponible": []}


def case_folder(root, slug):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", slug) or len(slug) > 120:
        raise ValueError("Usa un identificador corto con guiones, letras y números")
    return safe(root, root / "privado" / "candidaturas" / slug)


def scaffold(root, slug):
    if inspect_state(root)["estado"] == "revisar":
        raise ValueError("Revisa primero el perfil")
    folder = case_folder(root, slug)
    folder.mkdir(parents=True, exist_ok=True)
    for name, sections in HEADERS.items():
        path = safe(root, folder / name)
        if not path.exists():
            with path.open("x", encoding="utf-8") as file:
                file.write("# " + path.stem.capitalize() + "\n\n")
                for title in sections:
                    file.write("## " + title + "\n\n")
    return folder.relative_to(root)


def audit_case(root, slug):
    folder = case_folder(root, slug)
    refs = set()
    for name, titles in HEADERS.items():
        body = safe(root, folder / name).read_text(encoding="utf-8-sig")
        parts = re.split(r"^## (.+?)\s*$", body, flags=re.M)
        sections = dict(zip(parts[1::2], parts[2::2]))
        if any(not filled(sections.get(t)) for t in titles):
            raise ValueError("Secciones incompletas en " + name)
        ids = set(re.findall(r"\bR\d{2,}\b", sections["Requisitos"] if name == "vacante.md" else body))
        if not ids or refs and not ids <= refs:
            raise ValueError("Faltan requisitos o hay referencias ajenas en " + name)
        if not refs:
            refs = ids
    return True


def session_context(root):
    """Solo etiquetas de estado. Nunca transmite valores, rutas ni texto de las fuentes."""
    result = inspect_state(root, all_tasks=True)
    return {"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": "CV_ESTADO_INICIAL " + json.dumps(result, ensure_ascii=True),
    }}
