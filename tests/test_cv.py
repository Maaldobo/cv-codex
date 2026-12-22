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
        cv.release(args)
        cv.release(args)
        self.assertEqual({p.name for p in (version / "entrega").iterdir()}, {"cv.pdf", "cv.tex"})
        for path in (self.source, self.vacancy, version / "cv.tex", version / "cv.pdf"):
            with self.subTest(file=path.name):
                before = path.read_bytes()
                path.write_bytes(before + b" ")
                with self.assertRaises(ValueError):
                    cv.release(args)
                path.write_bytes(before)
        self.facts["F002"]["texto"] = "Precisión posterior"
        cv.write_json(self.ledger, self.facts)
        with self.assertRaises(ValueError):
            cv.release(args)


if __name__ == "__main__":
    unittest.main()
