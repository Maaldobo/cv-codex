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
