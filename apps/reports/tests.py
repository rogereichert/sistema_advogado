from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase

class BaseAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="agendaowner", password="Testpass123!", cpf="11111111111", email="a@example.test")
        cls.editor = User.objects.create_user(username="agendaeditor", password="Testpass123!", cpf="22222222222", email="b@example.test")
        cls.reader = User.objects.create_user(username="agendareader", password="Testpass123!", cpf="33333333333", email="c@example.test")
        cls.stranger = User.objects.create_user(username="agendastranger", password="Testpass123!", cpf="44444444444", email="d@example.test")
        cls.client_record = Client.objects.create(nome_completo="Cliente Confidencial", cpf="12345678901")
        cls.status = CaseStatus.objects.create(nome="Em andamento")
        cls.case = LegalCase.objects.create(cliente=cls.client_record, status=cls.status, titulo="Processo Privado", descricao="Teste", responsavel=cls.owner)
        CaseParticipant.objects.create(caso=cls.case, usuario=cls.editor, papel=CaseParticipant.Role.COLLABORATOR)
        CaseParticipant.objects.create(caso=cls.case, usuario=cls.reader, papel=CaseParticipant.Role.READ_ONLY)

from unittest.mock import patch
from apps.reports.services import ClientDossierService

class DossierAccessTests(BaseAccessTests):
    def test_terceiro_nao_pode_gerar_dossie(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("reports:client_dossier", kwargs={"client_pk": self.client_record.pk}))
        self.assertEqual(response.status_code, 404)

    def test_leitor_pode_gerar_dossie_de_caso_visivel(self):
        self.client.force_login(self.reader)
        with patch("apps.reports.views.ClientDossierPDF") as pdf_class:
            pdf_class.return_value.build.return_value = b"%PDF-test"
            response = self.client.get(reverse("reports:client_dossier", kwargs={"client_pk": self.client_record.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")

    def test_servico_nao_retorna_casos_sem_permissao(self):
        self.assertFalse(ClientDossierService(self.client_record, usuario=self.stranger).get_cases().exists())
        self.assertEqual(ClientDossierService(self.client_record, usuario=self.reader).get_cases().count(), 1)

    def test_post_nao_inclui_caso_de_terceiro(self):
        another = LegalCase.objects.create(cliente=self.client_record, status=self.status, titulo="Outro processo", descricao="Teste", responsavel=self.stranger)
        self.client.force_login(self.reader)
        with patch("apps.reports.views.ClientDossierPDF") as pdf_class:
            pdf_class.return_value.build.return_value = b"%PDF-test"
            response = self.client.post(reverse("reports:client_dossier", kwargs={"client_pk": self.client_record.pk}), {"cases":[str(self.case.pk),str(another.pk)], "sections":["cases"]})
            self.assertEqual(response.status_code, 200)
            data = pdf_class.call_args.args[0]
            self.assertEqual(list(data["cases"].values_list("pk", flat=True)), [self.case.pk])
