from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseHistory, CaseStatus, LegalCase
from apps.documents.models import Document


class DocumentStorageIntegrityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="storage_owner", password="Testpass123!", cpf="99887766550", email="storage@example.test")
        client = Client.objects.create(nome_completo="Cliente storage", cpf="99887766551")
        status = CaseStatus.objects.create(nome="Em andamento")
        cls.case = LegalCase.objects.create(cliente=client, status=status, titulo="Storage", descricao="Teste", responsavel=cls.user)

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        setting = override_settings(MEDIA_ROOT=self.directory.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.client.force_login(self.user)

    def test_upload_historico_falha_limpa_arquivo_e_banco(self):
        with patch("apps.documents.views.CaseHistory.objects.create", side_effect=RuntimeError("histórico indisponível")):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse("documents:upload", kwargs={"case_pk": self.case.pk}), {
                    "arquivos": SimpleUploadedFile("arquivo.txt", b"conteudo"), "descricao": "Teste"
                })
        self.assertFalse(Document.objects.filter(caso=self.case).exists())
        from pathlib import Path
        self.assertEqual(list(Path(self.directory.name).rglob("*.txt")), [])

    def test_exclusao_historico_falha_preserva_arquivo(self):
        doc = Document.objects.create(caso=self.case, arquivo=SimpleUploadedFile("prova.txt", b"prova"), nome_original="prova.txt", enviado_por=self.user)
        with patch("apps.documents.views.CaseHistory.objects.create", side_effect=RuntimeError("falha")):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse("documents:delete", kwargs={"pk": doc.pk}))
        self.assertTrue(Document.objects.filter(pk=doc.pk).exists())
        self.assertTrue(doc.arquivo.storage.exists(doc.arquivo.name))

    def test_exclusao_so_remove_arquivo_apos_commit(self):
        doc = Document.objects.create(caso=self.case, arquivo=SimpleUploadedFile("prova.txt", b"prova"), nome_original="prova.txt", enviado_por=self.user)
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(reverse("documents:delete", kwargs={"pk": doc.pk}))
            self.assertEqual(response.status_code, 302)
            self.assertTrue(doc.arquivo.storage.exists(doc.arquivo.name))
        self.assertEqual(len(callbacks), 1)
        self.assertFalse(Document.objects.filter(pk=doc.pk).exists())
        self.assertFalse(doc.arquivo.storage.exists(doc.arquivo.name))
