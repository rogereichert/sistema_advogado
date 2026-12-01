from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.documents.models import Document, PendingFileDeletion
from apps.documents.services.file_cleanup import process_pending_deletion


class PendingDeletionTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        settings = override_settings(MEDIA_ROOT=directory.name)
        settings.enable()
        self.addCleanup(settings.disable)

    def test_success_and_repeat_are_idempotent(self):
        name = default_storage.save("cleanup/one.txt", ContentFile(b"test"))
        pending = PendingFileDeletion.objects.create(arquivo=name)
        self.assertEqual(process_pending_deletion(pending.pk), "deleted")
        self.assertFalse(default_storage.exists(name))
        self.assertEqual(process_pending_deletion(pending.pk), "already_done")

    def test_storage_error_keeps_pending_for_retry(self):
        name = default_storage.save("cleanup/two.txt", ContentFile(b"test"))
        pending = PendingFileDeletion.objects.create(arquivo=name)
        with patch.object(default_storage, "delete", side_effect=OSError("disk offline")):
            self.assertEqual(process_pending_deletion(pending.pk), "failed")
        pending.refresh_from_db()
        self.assertEqual(pending.tentativas, 1)
        self.assertTrue(default_storage.exists(name))
        self.assertEqual(process_pending_deletion(pending.pk), "deleted")

    def test_dry_run_does_not_delete(self):
        name = default_storage.save("cleanup/three.txt", ContentFile(b"test"))
        PendingFileDeletion.objects.create(arquivo=name)
        call_command("recuperar_exclusoes_documentos", "--dry-run")
        self.assertTrue(default_storage.exists(name))
        self.assertEqual(PendingFileDeletion.objects.count(), 1)

    def test_missing_file_is_safe(self):
        pending = PendingFileDeletion.objects.create(arquivo="cleanup/missing.txt")
        self.assertEqual(process_pending_deletion(pending.pk), "deleted")
