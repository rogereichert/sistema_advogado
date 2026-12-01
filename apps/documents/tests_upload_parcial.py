from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseHistory, CaseStatus, LegalCase
from apps.documents.models import Document


class PartialUploadRecoveryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="partial_owner", password="Testpass123!",
            cpf="99887766560", email="partial@example.test",
        )
        client = Client.objects.create(nome_completo="Cliente parcial", cpf="99887766561")
        status = CaseStatus.objects.create(nome="Em andamento")
        cls.case = LegalCase.objects.create(
            cliente=client, status=status, titulo="Upload parcial",
            descricao="Teste", responsavel=cls.user,
        )

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        setting = override_settings(MEDIA_ROOT=self.directory.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.client.force_login(self.user)

    def test_falha_apos_gravacao_parcial_remove_arquivo_e_registros(self):
        storage = Document._meta.get_field("arquivo").storage
        original_save = storage.save

        def partial_then_fail(name, content, *args, **kwargs):
            # Simulate an interrupted storage write, not a successful save.
            path = Path(self.directory.name) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"partial")
            raise OSError("disco interrompido")

        with patch.object(storage, "save", side_effect=partial_then_fail):
            with self.assertRaises(OSError):
                self.client.post(
                    reverse("documents:upload", kwargs={"case_pk": self.case.pk}),
                    {"arquivos": SimpleUploadedFile("parcial.txt", b"completo"),
                     "descricao": "Teste"},
                )
        self.assertFalse(Document.objects.filter(caso=self.case).exists())
        self.assertFalse(CaseHistory.objects.filter(caso=self.case, titulo="Documento anexado").exists())
        self.assertEqual(list(Path(self.directory.name).rglob("*.txt")), [])

    def test_upload_normal_preserva_arquivo_e_historico(self):
        response = self.client.post(
            reverse("documents:upload", kwargs={"case_pk": self.case.pk}),
            {"arquivos": SimpleUploadedFile("valido.txt", b"conteudo"),
             "descricao": "Teste"},
        )
        self.assertEqual(response.status_code, 302)
        doc = Document.objects.get(caso=self.case)
        self.assertTrue(doc.arquivo.storage.exists(doc.arquivo.name))
        self.assertTrue(CaseHistory.objects.filter(caso=self.case, titulo="Documento anexado").exists())
