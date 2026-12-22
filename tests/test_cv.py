import importlib.util
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cv


class CVTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.folder = self.root / "privado" / "candidaturas" / "caso-ficticio"
        self.folder.mkdir(parents=True)
        root_mock = patch.object(cv, "ROOT", self.root)
        root_mock.start()
        self.addCleanup(root_mock.stop)
        self.source = self.folder / "cv.md"
        self.source.write_text("# Nombre de prueba <!-- facts:F001 -->\n## Proyectos\n"
                               "### Feria de prueba <!-- facts:F002 -->\n"
                               "Integración de C# y APIs para todo México al 25%. <!-- facts:F002 -->\n"
                               "[Portafolio](https://example.org/ruta_uno?x=1&y=2#caso) <!-- facts:F001 -->\n",
                               encoding="utf-8")
        self.vacancy = self.folder / "vacante.md"
        self.vacancy.write_text("Ejercicio de software", encoding="utf-8")
        self.ledger = self.root / "privado" / "perfil" / "evidencia.json"
        self.ledger.parent.mkdir()
        self.facts = {k: dict(texto="Prueba", fuente="Ficha", procedencia="Ejemplo",
                              fecha="2026-01-01", confirmacion="Ejercicio",
                              estado="confirmado", uso="cv") for k in ("F001", "F002")}
        cv.write_json(self.ledger, self.facts)
        mock = patch.object(cv, "LEDGER", self.ledger)
        mock.start()
        self.addCleanup(mock.stop)
        self.args = SimpleNamespace(markdown=self.source, solo_tex=False, max_paginas=2, motor="tectonic")

    def test_rejects_external_files(self):
        self.args.markdown = self.root / "cv.md"
        with self.assertRaises(ValueError):
            cv.prepare(self.args)
        self.assertFalse((self.root / "versiones").exists())

    def test_rejects_unsupported_claims_and_private_facts(self):
        self.facts["F002"]["uso"] = "interno"
        cv.write_json(self.ledger, self.facts)
        with self.assertRaises(ValueError):
            cv.render(self.source)
        self.source.write_text("# Nombre <!-- facts:F001 -->\nAfirmación sin referencia", encoding="utf-8")
        with self.assertRaises(ValueError):
            cv.render(self.source)

    def test_derived_claim_depends_on_verified_operands(self):
        self.facts["F002"].update(estado="derivado", calculo="Suma de periodos", bases=["F003"])
        cv.write_json(self.ledger, self.facts)
        with self.assertRaises(ValueError):
            cv.render(self.source)

    def test_tex_available_without_engine(self):
        with patch.object(shutil, "which", return_value=None), self.assertRaises(ValueError):
            cv.prepare(self.args)
        version, = (self.folder / "versiones").iterdir()
        report = cv.read_json(version / "revision.json")
        self.assertEqual(report["compilacion"], "no_ejecutado")
        self.assertTrue((version / "cv.tex").is_file())
        self.assertFalse((version / "cv.pdf").exists())

    def test_offline_cache_miss_precedes_version(self):
        with patch.object(cv, "os", SimpleNamespace(environ={"CODEX_SANDBOX_NETWORK_DISABLED": "1"})), \
                patch.object(shutil, "which", return_value="tectonic"), \
                patch.object(cv.subprocess, "run", return_value=SimpleNamespace(returncode=1)) as run:
            with self.assertRaisesRegex(ValueError, "sin red"):
                cv.prepare(self.args)
            self.assertFalse((self.folder / "versiones").exists())
            self.assertEqual(run.call_count, 1)
            self.assertIn("--only-cached", run.call_args.args[0])
            self.args.solo_tex = True
            cv.prepare(self.args)
            self.assertEqual(run.call_count, 1)

    @patch.object(cv, "os", SimpleNamespace(environ={}))
    def test_download_retry_in_same_version(self):
        results = iter([1, 0])

        def engine(cmd, cwd, **kwargs):
            self.assertIn("--untrusted", cmd)
            self.assertGreater(kwargs["timeout"], 0)
            code = next(results)
            self.assertFalse((cwd / "cv.pdf").exists())
            (cwd / "cv.pdf").write_bytes(b"partial" if code else b"complete")
            return SimpleNamespace(returncode=code, stdout=b"error sending request" if code else b"OK")

        with patch.object(shutil, "which", return_value="tectonic"), \
                patch.object(cv.subprocess, "run", side_effect=engine), \
                patch.object(cv.time, "sleep"), patch.object(cv, "check_pdf", return_value=1):
            cv.prepare(self.args)
        version, = (self.folder / "versiones").iterdir()
        report = cv.read_json(version / "revision.json")
        self.assertEqual(report["intentos"], 2)
        self.assertEqual(report["compilacion"], "aprobado")
        self.assertIn(b"error sending request", (version / "compilacion.log").read_bytes())
        self.assertEqual((version / "cv.pdf").read_bytes(), b"complete")

    def test_retry_limits(self):
        for engine, error, expected in [("tectonic", b"couldn't get it from the internet", 3),
                                        ("tectonic", b"Undefined control sequence", 1),
                                        ("pdflatex", b"error sending request", 1)]:
            with self.subTest(engine=engine, error=error), patch.object(cv.time, "sleep"), \
                    patch.object(cv.subprocess, "run", return_value=SimpleNamespace(
                        returncode=1, stdout=error)) as run, self.assertRaises(ValueError):
                report = {}
                cv.compile_pdf([engine], self.folder, report)
            self.assertEqual(run.call_count, expected)
            self.assertEqual(report["compilacion"], "fallido")

    def test_sql_preserves_data_and_source(self):
        import sqlite3
        raw = ("SELECT 'a''&lt;', 4 &gt;= 3 AND 2 &lt; 3, 3 &#62; 1, 2 &#x3c; 4 "
               "/* &lt; */ -- &gt;\r\n")
        original = self.folder / "entrada.sql"
        original.write_bytes(raw.encode())
        cv.save_sql(self.folder.name, "entrada.sql", "salida.sql")
        restored = (self.folder / "salida.sql").read_bytes().decode()
        self.assertEqual(original.read_bytes(), raw.encode())
        self.assertTrue(restored.endswith("/* &lt; */ -- &gt;\r\n"))
        self.assertEqual(cv.sql_operators(restored), restored)
        quoted = '"&lt;" [&gt;] ' + chr(96) + "&lt;" + chr(96)
        self.assertEqual(cv.sql_operators(quoted), quoted)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.assertEqual(db.execute(restored).fetchone(), ("a'&lt;", 1, 1, 1))
        with self.assertRaises(FileExistsError):
            cv.save_sql(self.folder.name, "entrada.sql", "salida.sql")
        with self.assertRaises(ValueError):
            cv.save_sql(self.folder.name, "entrada.sql", "../fuera.sql")

    def status(self):
        import io
        with patch.object(cv, "audit_case"), patch("sys.stdout", new_callable=io.StringIO) as output:
            cv.review_status(self.folder.name)
            return output.getvalue()

    def test_review_without_approval(self):
        self.assertIn("Sin versiones", self.status())
        self.args.solo_tex = True
        cv.prepare(self.args)
        self.assertIn("Sin aprobación", self.status())
        version, = (self.folder / "versiones").iterdir()
        (version / "aprobacion.json").write_bytes(b"{")
        self.assertIn("No se pudo validar", self.status())

    @unittest.skipUnless(shutil.which("tectonic") and importlib.util.find_spec("pypdf"),
                         "Requiere Tectonic y pypdf")
    def test_pdf_links_approval_and_stale_versions(self):
        cv.prepare(self.args)
        version, = (self.folder / "versiones").iterdir()
        args = SimpleNamespace(version=version)
        report = cv.read_json(version / "revision.json")
        self.assertEqual(report["extraccion"], "aprobado")
        with self.assertRaises(FileNotFoundError):
            cv.release(args)
        consent = dict(version=version.name, decision="aprobado", editorial="aprobado", visual="aprobado",
                       fecha="2026-01-01", referencia="prueba sintética", respuesta="Aprobación simulada",
                       huellas=report["huellas"])
        cv.write_json(version / "aprobacion.json", consent)
        self.assertIn("Aprobación registrada vigente", self.status())
        consent["simulada"] = True
        cv.write_json(version / "aprobacion.json", consent)
        self.assertIn("Aprobación simulada vigente", self.status())
        self.assertNotIn("Entrega local verificada", self.status())
        cv.release(args)
        cv.release(args)
        self.assertIn("Entrega local verificada", self.status())
        delivered = version / "entrega" / "cv.pdf"
        delivered.write_bytes(b"invalid")
        self.assertIn("No se pudo validar", self.status())
        delivered.write_bytes((version / "cv.pdf").read_bytes())
        self.assertEqual({p.name for p in (version / "entrega").iterdir()}, {"cv.pdf", "cv.tex"})
        for path in (self.source, self.vacancy, version / "cv.tex", version / "cv.pdf"):
            with self.subTest(file=path.name):
                before = path.read_bytes()
                path.write_bytes(before + b" ")
                with self.assertRaises(ValueError):
                    cv.release(args)
                self.assertIn("No se pudo validar", self.status())
                path.write_bytes(before)
        self.facts["F002"]["texto"] = "Precisión posterior"
        cv.write_json(self.ledger, self.facts)
        with self.assertRaises(ValueError):
            cv.release(args)


if __name__ == "__main__":
    unittest.main()
