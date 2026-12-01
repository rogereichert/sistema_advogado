from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase
from apps.documents.models import Document, RequiredDocument


class DocumentAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="doc_owner", password="Testpass123!", cpf="11111111111", email="doc_owner@example.test")
        cls.editor = User.objects.create_user(username="doc_editor", password="Testpass123!", cpf="22222222222", email="doc_editor@example.test")
        cls.reader = User.objects.create_user(username="doc_reader", password="Testpass123!", cpf="33333333333", email="doc_reader@example.test")
        cls.stranger = User.objects.create_user(username="doc_stranger", password="Testpass123!", cpf="44444444444", email="doc_stranger@example.test")
        cls.client_record = Client.objects.create(nome_completo="Cliente protegido", cpf="12345678901")
        cls.status = CaseStatus.objects.create(nome="Em andamento")
        cls.case = LegalCase.objects.create(cliente=cls.client_record, status=cls.status, titulo="Caso documental protegido", descricao="Teste", responsavel=cls.owner)
        CaseParticipant.objects.create(caso=cls.case, usuario=cls.editor, papel=CaseParticipant.Role.COLLABORATOR)
        CaseParticipant.objects.create(caso=cls.case, usuario=cls.reader, papel=CaseParticipant.Role.READ_ONLY)
        cls.required = RequiredDocument.objects.create(caso=cls.case, nome="Comprovante")

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.settings_override = override_settings(MEDIA_ROOT=self.temp_dir.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.document = Document.objects.create(
            caso=self.case,
            arquivo=SimpleUploadedFile("sigiloso.txt", b"conteudo protegido"),
            nome_original="sigiloso.txt",
            enviado_por=self.owner,
        )

    def test_listagem_nao_expoe_documentos_clientes_ou_extensoes(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("documents:list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "sigiloso.txt")
        self.assertNotContains(response, "Cliente protegido")
        self.assertNotIn(self.document, response.context["documents"])
        self.assertNotIn(self.client_record, response.context["clients"])
        self.assertNotIn("txt", response.context["extensions"])

    def test_download_permitido_para_responsavel_colaborador_e_leitor(self):
        for user in (self.owner, self.editor, self.reader):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(reverse("documents:download", kwargs={"pk": self.document.pk}))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(b"".join(response.streaming_content), b"conteudo protegido")

    def test_usuario_sem_vinculo_nao_acessa_documentos(self):
        self.client.force_login(self.stranger)
        routes = [
            ("documents:download", {"pk": self.document.pk}, "get"),
            ("documents:upload", {"case_pk": self.case.pk}, "get"),
            ("documents:delete", {"pk": self.document.pk}, "post"),
            ("documents:required_create", {"case_pk": self.case.pk}, "get"),
            ("documents:required_toggle", {"pk": self.required.pk}, "post"),
            ("documents:required_delete", {"pk": self.required.pk}, "post"),
        ]
        for name, kwargs, method in routes:
            with self.subTest(route=name):
                response = getattr(self.client, method)(reverse(name, kwargs=kwargs))
                self.assertEqual(response.status_code, 404)
        self.assertTrue(Document.objects.filter(pk=self.document.pk).exists())
        self.required.refresh_from_db()
        self.assertFalse(self.required.recebido)

    def test_leitor_nao_modifica_documentos(self):
        self.client.force_login(self.reader)
        routes = [
            ("documents:upload", {"case_pk": self.case.pk}, "post"),
            ("documents:delete", {"pk": self.document.pk}, "post"),
            ("documents:required_create", {"case_pk": self.case.pk}, "post"),
            ("documents:required_toggle", {"pk": self.required.pk}, "post"),
            ("documents:required_delete", {"pk": self.required.pk}, "post"),
        ]
        for name, kwargs, method in routes:
            with self.subTest(route=name):
                response = getattr(self.client, method)(reverse(name, kwargs=kwargs), {})
                self.assertEqual(response.status_code, 403)
        self.assertTrue(Document.objects.filter(pk=self.document.pk).exists())
        self.assertTrue(RequiredDocument.objects.filter(pk=self.required.pk).exists())

    def test_colaborador_pode_enviar_documento(self):
        self.client.force_login(self.editor)
        response = self.client.post(reverse("documents:upload", kwargs={"case_pk": self.case.pk}), {
            "arquivos": SimpleUploadedFile("novo.txt", b"arquivo autorizado"),
            "descricao": "Teste",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Document.objects.filter(caso=self.case, nome_original="novo.txt").exists())

    @patch("apps.documents.views.create_pending_document_notification")
    def test_responsavel_pode_solicitar_documento(self, mocked_notification):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("documents:required_create", kwargs={"case_pk": self.case.pk}), {"nome": "RG"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(RequiredDocument.objects.filter(caso=self.case, nome="RG").exists())


class UploadValidationTests(TestCase):
    def test_rejeita_pdf_com_conteudo_invalido(self):
        from apps.documents.forms import DocumentUploadForm
        form = DocumentUploadForm(files={
            "arquivos": SimpleUploadedFile("falso.pdf", b"nao e pdf"),
        })
        self.assertFalse(form.is_valid())
        self.assertIn("arquivos", form.errors)

    def test_aceita_txt_utf8(self):
        from apps.documents.forms import DocumentUploadForm
        form = DocumentUploadForm(files={
            "arquivos": SimpleUploadedFile("valido.txt", b"conteudo valido"),
        })
        self.assertTrue(form.is_valid(), form.errors)

    @override_settings(DEBUG=True)
    def test_media_nao_tem_rota_publica(self):
        from django.urls import resolve, Resolver404
        with self.assertRaises(Resolver404):
            resolve("/media/clientes/000001/casos/000001/documentos/segredo.pdf")
