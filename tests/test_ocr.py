import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import leer_cv_pdf as reader

try:
    import pypdf
except ImportError:
    pypdf = None


def page(text="", images=()):
    return SimpleNamespace(extract_text=lambda: text, images=images)


@unittest.skipIf(pypdf is None, "Requiere pypdf")
class PdfReaderTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.pdf = Path(directory.name) / "documento de ensayo.pdf"
        self.original = b"contenido de prueba del adjunto"
        self.pdf.write_bytes(self.original)

    def read(self, pages):
        document = SimpleNamespace(pages=pages, is_encrypted=False)
        with patch("pypdf.PdfReader", return_value=document):
            result = reader.read_pdf(self.pdf, "es")
        self.assertEqual(self.pdf.read_bytes(), self.original)
        return result

    def test_text_layer_does_not_need_a_renderer_or_ocr(self):
        digital = "Experiencia en archivo y atención a proveedores."
        with patch.object(reader, "scan_page") as scan:
            result = self.read([page(digital)])
        scan.assert_not_called()
        self.assertTrue(result["completo"])
        self.assertEqual(result["paginas"], [
            {"pagina": 1, "metodo": "capa_texto", "texto": digital}
        ])

    def test_pdf_mixto_uses_ocr_only_on_scans(self):
        with patch.object(reader, "scan_page",
                          return_value={"metodo": "ocr_windows", "texto": "texto reconocido"}) as scan:
            result = self.read([page("Experiencia de tres años en archivo."),
                                page(), page("Pág. 3", images=[object()])])
        self.assertTrue(result["completo"])
        self.assertEqual([call.args[2] for call in scan.call_args_list], [2, 3])
        self.assertEqual([p["metodo"] for p in result["paginas"]],
                         ["capa_texto", "ocr_windows", "ocr_windows"])

    def test_partial_read_preserves_the_other_pages(self):
        with patch.object(reader.shutil, "which", return_value=None):
            result = self.read([page(), page("Resumen de formación y experiencia.")])
        self.assertFalse(result["completo"])
        self.assertEqual(result["paginas"][0]["metodo"], "no_leida")
        self.assertEqual(result["paginas"][0]["problema"], "pdftoppm_no_disponible")
        self.assertEqual(result["paginas"][1]["metodo"], "capa_texto")


class RenderTest(unittest.TestCase):
    def test_uses_temporary_image_and_removes_it(self):
        def render(command):
            Path(command[-1] + ".png").write_bytes(b"renderizado de prueba")
            return ""

        def ocr(image, language):
            self.assertTrue(image.is_file())
            self.assertEqual(language, "es")
            return ("ocr_tesseract", "es", "Texto reconocido")

        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            with patch.object(reader, "run_tool", side_effect=render), \
                    patch.object(reader, "recognize", side_effect=ocr):
                result = reader.scan_page("pdftoppm", Path("adjunto.pdf"), 2, directory, "es")
            self.assertEqual(result["metodo"], "ocr_tesseract")
            self.assertEqual(list(directory.iterdir()), [])

    def test_missing_ocr_is_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(reader, "run_tool"), patch.object(reader, "recognize", return_value=None):
                result = reader.scan_page("pdftoppm", Path("adjunto.pdf"), 1, Path(temp), "es")
        self.assertIn("problema", result)

class AutomaticLanguageTest(unittest.TestCase):
    english = "Warehouse inventory assistant. Work experience with stock count and labels."
    spanish = "Auxiliar de almacén con experiencia en control de inventario y jornada completa."

    def test_english_uses_english_recognition(self):
        with patch.object(reader, "recognize", side_effect=[
            ("ocr_windows", "es-MX", self.english),
            ("ocr_tesseract", "en", self.english),
        ]) as recognize:
            result = reader.ocr_page(Path("pagina.png"), "auto")
        self.assertEqual([c.args[1] for c in recognize.call_args_list], ["es", "en"])
        self.assertEqual(result["metodo"], "ocr_tesseract")
        self.assertEqual(result["idioma"], "en")
        self.assertEqual(result["idioma_detectado"], "en")

    def test_spanish_uses_native_result_without_second_pass(self):
        with patch.object(reader, "recognize",
                          return_value=("ocr_windows", "es-MX", self.spanish)) as recognize:
            result = reader.ocr_page(Path("pagina.png"), "auto")
        recognize.assert_called_once_with(Path("pagina.png"), "es")
        self.assertEqual(result["idioma"], "es-MX")
        self.assertEqual(result["idioma_detectado"], "es")

    def test_missing_english_leaves_spanish_reading_provisional(self):
        with patch.object(reader, "recognize",
                          side_effect=[("ocr_windows", "es-MX", self.english), None]):
            result = reader.ocr_page(Path("pagina.png"), "auto")
        self.assertEqual(result["idioma"], "es-MX")
        self.assertEqual(result["idioma_detectado"], "en")
        self.assertIn("problema", result)
        self.assertEqual(result["texto"], self.english)

    def test_english_only_installation(self):
        with patch.object(reader, "recognize",
                          side_effect=[None, ("ocr_tesseract", "en", self.english)]):
            result = reader.ocr_page(Path("pagina.png"), "auto")
        self.assertEqual(result["idioma"], "en")
        self.assertNotIn("problema", result)

    def test_short_text_is_indeterminate(self):
        with patch.object(reader, "recognize", side_effect=[("ocr_windows", "es-MX", "IB-39"), None]):
            result = reader.ocr_page(Path("pagina.png"), "auto")
        self.assertIn("aviso", result)
        self.assertNotIn("idioma_detectado", result)

    def test_explicit_language_keeps_existing_behavior(self):
        with patch.object(reader, "recognize",
                          return_value=("ocr_tesseract", "en", self.english)) as recognize:
            result = reader.ocr_page(Path("pagina.png"), "en")
        recognize.assert_called_once_with(Path("pagina.png"), "en")
        self.assertEqual(result["idioma"], "en")


class TesseractConfigTest(unittest.TestCase):
    def test_portable_executable_and_model_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            private = root / "privado"
            private.mkdir()
            executable = root / "tesseract.exe"
            executable.touch()
            models = root / "modelos"
            models.mkdir()
            (private / "ocr.json").write_text(json.dumps({
                "tesseract": str(executable), "directorio_datos": str(models)
            }), encoding="utf-8")
            with patch.object(reader, "ROOT", root):
                self.assertEqual(reader.tesseract_options(),
                                 (str(executable), ["--tessdata-dir", str(models)]))

    def test_portable_config_rejects_relative_executable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            private = root / "privado"
            private.mkdir()
            (private / "ocr.json").write_text(json.dumps({
                "tesseract": "tesseract.exe", "directorio_datos": str(root)
            }), encoding="utf-8")
            with patch.object(reader, "ROOT", root), self.assertRaises(ValueError):
                reader.tesseract_options()
