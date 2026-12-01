from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings
from io import StringIO


class FileAuditTests(SimpleTestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.media = Path(self.temp.name)
        self.setting = override_settings(MEDIA_ROOT=self.temp.name, STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        })
        self.setting.enable()
        self.addCleanup(self.setting.disable)

    def run_audit(self, references, pending, *args):
        output = StringIO()
        with patch("apps.documents.management.commands.auditar_arquivos_documentos.Document.objects") as docs, \
             patch("apps.documents.management.commands.auditar_arquivos_documentos.PendingFileDeletion.objects") as queue:
            docs.exclude.return_value.values_list.return_value = references
            queue.values_list.return_value = pending
            call_command("auditar_arquivos_documentos", *args, stdout=output)
        return output.getvalue()

    def test_reports_missing_and_unreferenced_without_deleting(self):
        file = self.media / "clientes/000001/casos/000002/documentos/orphan.pdf"
        file.parent.mkdir(parents=True)
        file.write_bytes(b"keep")
        output = self.run_audit(["clientes/000001/casos/000002/documentos/missing.pdf"], [])
        self.assertIn("Documentos com arquivo ausente: 1", output)
        self.assertIn("Arquivos sem referência (candidatos; NÃO excluir automaticamente): 1", output)
        self.assertEqual(file.read_bytes(), b"keep")

    def test_pending_file_is_not_orphan_candidate(self):
        name = "clientes/000001/casos/000002/documentos/pending.pdf"
        file = self.media / name
        file.parent.mkdir(parents=True)
        file.write_bytes(b"pending")
        output = self.run_audit([], [name])
        self.assertIn("Exclusões pendentes com arquivo presente: 1", output)
        self.assertIn("Arquivos sem referência (candidatos; NÃO excluir automaticamente): 0", output)

    def test_referenced_file_is_not_orphan(self):
        name = "clientes/000001/casos/000002/documentos/live.pdf"
        file = self.media / name
        file.parent.mkdir(parents=True)
        file.write_bytes(b"live")
        output = self.run_audit([name], [])
        self.assertIn("Documentos com arquivo ausente: 0", output)
        self.assertIn("Arquivos sem referência (candidatos; NÃO excluir automaticamente): 0", output)

    def test_rejects_negative_limit(self):
        with self.assertRaises(CommandError):
            self.run_audit([], [], "--limit=-1")
