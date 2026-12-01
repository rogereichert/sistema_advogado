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

from datetime import timedelta
from django.utils import timezone
from apps.agenda.models import AgendaEvent

class AgendaAccessTests(BaseAccessTests):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.event = AgendaEvent.objects.create(caso=cls.case, tipo="audiencia", titulo="Audiencia Confidencial", data=timezone.localdate()+timedelta(days=1), criado_por=cls.owner)

    def test_listagem_nao_expoe_evento_de_terceiro(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("agenda:list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Audiencia Confidencial")
        self.assertEqual(response.context["upcoming_count"], 0)

    def test_leitor_nao_pode_criar_evento(self):
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(reverse("agenda:create", kwargs={"case_pk": self.case.pk})).status_code, 403)

    def test_terceiro_nao_pode_criar_evento(self):
        self.client.force_login(self.stranger)
        self.assertEqual(self.client.get(reverse("agenda:create", kwargs={"case_pk": self.case.pk})).status_code, 404)

    def test_leitor_nao_pode_alterar_evento(self):
        self.client.force_login(self.reader)
        for name in ("update", "confirm", "reschedule", "complete", "not_completed", "cancel", "google_resend"):
            with self.subTest(name=name):
                method = self.client.get if name == "update" else self.client.post
                response = method(reverse("agenda:"+name, kwargs={"pk": self.event.pk}))
                self.assertEqual(response.status_code, 403)

    def test_terceiro_nao_pode_alterar_evento(self):
        self.client.force_login(self.stranger)
        for name in ("update", "confirm", "reschedule", "complete", "not_completed", "cancel", "google_resend"):
            with self.subTest(name=name):
                method = self.client.get if name == "update" else self.client.post
                response = method(reverse("agenda:"+name, kwargs={"pk": self.event.pk}))
                self.assertEqual(response.status_code, 404)

    def test_colaborador_pode_abrir_edicao(self):
        self.client.force_login(self.editor)
        response = self.client.get(reverse("agenda:update", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 200)
