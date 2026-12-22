import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from privacidad import FILES, MANIFEST, ROOT, git, refresh, scan, verify


class ScannerTest(unittest.TestCase):
    def test_address_contact_and_custom_exclusions(self):
        for value in ("persona" + "@" + "example.org", "5" * 10,
                      "C" + ":/" + "Users" + "/test", "privado ficticio", "ghp_" + "x" * 30):
            with self.assertRaises(ValueError):
                scan(value.encode(), ["privado ficticio"])

    def test_rejects_binary(self):
        with self.assertRaises(ValueError):
            scan(b"foo\0bar")


@unittest.skipUnless(shutil.which("git"), "Requiere Git")
class IndexTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        git(self.root, "init", "-q")
        for name in FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        refresh(self.root)
        git(self.root, "add", "--", *sorted(FILES), MANIFEST)

    def test_generated_files_ignored_even_after_add(self):
        for name in ("privado/perfil/evidencia.json", "privado/POSTULACIONES.md",
                     "privado/candidaturas/caso/versiones/cv.pdf", "privado/entradas/cv.docx",
                     "privado/busquedas/resultados.md", "curriculum.pdf", "archivo.md",
                     ".env", "scripts/perfil.txt", "tests/informe.log", ".agents/skills/cv.md"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("dato de prueba")
            git(self.root, "check-ignore", "-q", "--", name)
        git(self.root, "add", "--all")
        self.assertEqual(verify(self.root), len(FILES) + 1)

    def test_forced_private_file_fails(self):
        path = self.root / "privado" / "datos.txt"
        path.parent.mkdir()
        path.write_text("privado")
        git(self.root, "add", "-f", "privado/datos.txt")
        with self.assertRaises(ValueError):
            verify(self.root)

    def test_secret_in_tracked_document_fails(self):
        path = self.root / "README.md"
        old = path.read_bytes()
        path.write_bytes(old + b"prueba" + b"@" + b"example.org")
        git(self.root, "add", "README.md")
        path.write_bytes(old)
        with self.assertRaisesRegex(ValueError, "correo"):
            verify(self.root)

    def test_unreviewed_change_fails(self):
        path = self.root / "README.md"
        path.write_bytes(path.read_bytes() + b"modificado")
        git(self.root, "add", "README.md")
        with self.assertRaisesRegex(ValueError, "huellas"):
            verify(self.root)
