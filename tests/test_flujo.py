import io
import json
import subprocess
from contextlib import redirect_stdout
from unittest.mock import patch
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cv
from perfil import audit_case, inspect_state, safe, scaffold


class FlowTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.original_root = Path(tmp.name)
        self.root = self.original_root.resolve()
        self.profile = self.root / "privado" / "perfil"
        self.prefs = self.profile / "preferencias.json"
        self.source = self.root / "privado" / "entradas"

    def save(self, path, obj):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj), encoding="utf-8")

    def test_blank_read_only(self):
        for task in ("buscar", "cv", "comparar", "perfil"):
            self.assertEqual(inspect_state(self.root, task)["estado"], "en_blanco")
        self.assertFalse(list(self.root.iterdir()))

    def test_empty_objects_and_placeholders(self):
        self.save(self.prefs, {"version": 1, "zona": "   ", "puestos": ["[puesto]", "{{rol}}"]})
        self.save(self.profile / "evidencia.json", {})
        (self.profile / "respuestas.md").write_text("# Preguntas\n\n", encoding="utf-8")
        self.assertEqual(inspect_state(self.root)["estado"], "en_blanco")

    def test_resumes_without_exposing_data(self):
        self.save(self.prefs, {"puestos": ["actividad reservada"]})
        result = inspect_state(self.root, "buscar")
        self.assertEqual(result["estado"], "parcial")
        self.assertEqual(result["faltan"], ["zona"])
        self.assertNotIn("reservada", str(result))
        self.save(self.prefs, {"puestos": ["ventas"], "zona": "remoto"})
        self.assertEqual(inspect_state(self.root, "buscar")["estado"], "listo")
        self.assertEqual(inspect_state(self.root, "comparar")["estado"], "parcial")

    def test_first_job_and_transferable_skills(self):
        self.save(self.prefs, {"habilidades": ["organización de talleres"]})
        self.assertEqual(inspect_state(self.root)["estado"], "listo")
        self.assertEqual(inspect_state(self.root, "cv")["estado"], "parcial")

    def test_incoming_cv_and_two_sources(self):
        self.source.mkdir(parents=True)
        first = self.source / "original.txt"
        first.write_text("actividad de prueba")
        self.assertEqual(inspect_state(self.root)["estado"], "pendiente_de_leer")
        (self.source / "segundo.txt").touch()
        self.assertEqual(inspect_state(self.root)["estado"], "revisar")
        self.assertEqual(first.read_text(), "actividad de prueba")

    def test_invalid_data_preserved(self):
        self.profile.mkdir(parents=True)
        for text in ("", "{", "[]", '{"version":10}', '{"zona":"a","zona":"b"}'):
            self.prefs.write_text(text)
            self.assertEqual(inspect_state(self.root)["estado"], "revisar")
            self.assertEqual(self.prefs.read_text(), text)

    def test_conflicting_profiles(self):
        self.profile.mkdir(parents=True)
        (self.profile / "otro-perfil.json").touch()
        self.assertEqual(inspect_state(self.root)["estado"], "revisar")

    def test_derived_data_and_permissions(self):
        path = self.profile / "evidencia.json"
        a = dict(texto="Taller", fuente="A", procedencia="B", fecha="2026-01-01",
                 confirmacion="D", estado="confirmado", uso="interno")
        b = dict(a, uso="cv", estado="derivado", bases=["F001"], calculo="Duración")
        self.save(path, {"F002": b})
        self.assertEqual(inspect_state(self.root)["estado"], "revisar")
        self.save(path, {"F001": a, "F002": b})
        self.assertEqual(inspect_state(self.root, "cv")["estado"], "parcial")
        self.save(path, {"F001": dict(a, uso="cv"), "F002": b})
        self.assertEqual(inspect_state(self.root, "cv")["estado"], "listo")

    def test_case_specific_interviews_and_practice(self):
        for slug, requirement, activity in (("taller-ventas-1", "R01", "Responder una reclamación"),
                                             ("taller-datos-2", "R02", "Conciliar un inventario")):
            folder = self.root / scaffold(self.root, slug)
            with self.assertRaises(ValueError):
                audit_case(self.root, slug)
            for doc in folder.glob("*.md"):
                body = doc.read_text(encoding="utf-8").replace("\n\n", f"\n{requirement} {activity}\n\n")
                doc.write_text(body, encoding="utf-8")
            scaffold(self.root, slug)
            self.assertTrue(audit_case(self.root, slug))
            for name in ("entrevistas.md", "pruebas.md"):
                doc = folder / name
                self.assertIn(activity, doc.read_text(encoding="utf-8"))
        practice = folder / "pruebas.md"
        practice.write_text(practice.read_text(encoding="utf-8").replace("R02", "R01"), encoding="utf-8")
        with self.assertRaises(ValueError):
            audit_case(self.root, slug)

    def test_tampered_references_in_cv_file(self):
        self.save(self.profile / "evidencia.json", {"F001": {"texto": "dato privado"}})
        result = inspect_state(self.root)
        self.assertEqual(result["estado"], "revisar")
        self.assertNotIn("dato privado", str(result))

    def test_answer_after_break_is_not_blank(self):
        self.profile.mkdir(parents=True)
        (self.profile / "respuestas.md").write_text("Prefiero omitir mi salario", encoding="utf-8")
        self.assertEqual(inspect_state(self.root)["estado"], "parcial")

    def test_rejects_traversal_and_hard_links(self):
        with self.assertRaises(ValueError):
            scaffold(self.root, "../fuera")
        p = self.root / "origen"
        p.touch()
        os.link(p, self.root / "duplicado")
        with self.assertRaises(ValueError):
            safe(self.root, p)

    def test_read_denied_is_never_blank(self):
        with patch("perfil.present", side_effect=PermissionError):
            self.assertEqual(inspect_state(self.root)["estado"], "revisar")

    def test_initial_snapshot_has_no_personal_fields(self):
        self.save(self.prefs, {"puestos": ["dato que no debe aparecer"]})
        hook = cv.session_context(self.root)["hookSpecificOutput"]
        self.assertEqual(hook["hookEventName"], "SessionStart")
        self.assertNotIn("dato que no debe aparecer", hook["additionalContext"])
        initial = json.loads(hook["additionalContext"].split(" ", 1)[1])
        self.assertEqual(initial["estado"], "con_datos")
        self.assertEqual(initial["faltan_por_tarea"]["buscar"], ["zona"])

    def test_invalid_input_stops_before_external_call(self):
        self.save(self.prefs, {"version": -1})
        with patch("cv.subprocess.run") as call, redirect_stdout(io.StringIO()):
            self.assertEqual(cv.start(self.root, "buscar", True), 2)
            call.assert_not_called()

    def test_preflight_sends_only_labels_to_read_only_cli(self):
        self.save(self.prefs, {"zona": "lugar de prueba"})
        with patch("cv.shutil.which", return_value="codex"), patch("cv.subprocess.run") as call:
            call.return_value.returncode = 0
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cv.start(self.root, "buscar", True), 0)
            args = call.call_args.args[0]
            self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
            self.assertIn("--ephemeral", args)
            message = call.call_args.kwargs["input"].decode()
            self.assertIn('"faltan": ["puestos"]', message)
            self.assertNotIn("lugar de prueba", message)

    def run_session(self, folder, *, tamper=False, identity=None):
        project = Path(__file__).resolve().parents[1]
        hooks = self.root / ".codex" / "hooks.json"
        hooks.parent.mkdir(exist_ok=True)
        cv.shutil.copyfile(project / ".codex/hooks.json", hooks)
        (self.root / "scripts").mkdir(exist_ok=True)
        entry = self.root / "scripts/perfil.py"
        cv.shutil.copyfile(project / "scripts/perfil.py", entry)
        if tamper:
            entry.write_bytes(entry.read_bytes() + b"# cambio sin revisar")
        hook = json.loads(hooks.read_text(encoding="utf-8"))
        handler = hook["hooks"]["SessionStart"][0]["hooks"][0]
        code = handler["command"].split(' -c "', 1)[1].removesuffix('"')
        self.assertEqual(handler["commandWindows"], 'python -I -B -c "' + code + '"')
        self.assertNotIn("git", code.lower())
        folder.mkdir(parents=True, exist_ok=True)
        # Intérprete conocido, sin Git u otras herramientas en PATH.
        return subprocess.run([sys.executable, "-I", "-B", "-c", code],
                              cwd=folder, env={**os.environ, **(identity or {}), "PATH": ""},
                              capture_output=True, text=True, timeout=10)

    def test_session_without_git_from_root_and_subdirectory(self):
        # Windows puede entregar TEMP mediante un alias corto de la ruta real.
        for folder in (self.original_root, self.root, self.root / "carpeta con espacios" / "sub"):
            with self.subTest(folder=folder):
                res = self.run_session(folder)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(json.loads(res.stdout), cv.session_context(self.root))
                self.assertIn("en_blanco", res.stdout)
        self.assertFalse((self.root / "privado").exists())
        self.assertFalse((self.root / ".git").exists())

    def test_session_ignores_environment_identity(self):
        marker = "PRUEBA_PRIVADA_ABC"
        self.save(self.prefs, {"puestos": [marker]})
        identity = {"USERNAME": marker, "USER": marker, "GIT_AUTHOR_NAME": marker}
        res = self.run_session(self.root, identity=identity)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn(marker, res.stdout + res.stderr)
        self.assertIn("zona", res.stdout)

    def test_session_rejects_changed_script(self):
        res = self.run_session(self.root, tamper=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertNotIn("CV_ESTADO_INICIAL", res.stdout)

    def test_project_privacy_defaults(self):
        config = (Path(__file__).resolve().parents[1] / ".codex/config.toml").read_text(encoding="utf-8")
        self.assertIn("[memories]", config)
        for field in ("use_memories", "generate_memories"):
            self.assertIn(field + " = false", config)
