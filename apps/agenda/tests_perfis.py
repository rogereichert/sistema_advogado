"""Regressao das permissoes funcionais nas operacoes de agenda."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.agenda.models import AgendaEvent
from apps.agenda.tests import BaseAccessTests
from apps.cases.models import CaseParticipant


class AgendaFunctionalRoleTests(BaseAccessTests):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.event = AgendaEvent.objects.create(
            caso=cls.case, tipo="audiencia", titulo="Compromisso protegido",
            data=timezone.localdate() + timedelta(days=1), criado_por=cls.owner,
        )
        cls.editor.perfil = User.Perfil.SECRETARY
        cls.editor.save(update_fields=["perfil"])
        cls.owner.perfil = User.Perfil.LAWYER
        cls.owner.save(update_fields=["perfil"])
        cls.stranger.perfil = User.Perfil.ADMIN
        cls.stranger.save(update_fields=["perfil"])

    def test_secretaria_colaboradora_nao_altera_compromisso(self):
        self.client.force_login(self.editor)
        for name in ("update", "confirm", "reschedule", "complete", "not_completed", "cancel", "google_resend"):
            with self.subTest(operacao=name):
                url = reverse("agenda:" + name, kwargs={"pk": self.event.pk})
                response = self.client.get(url) if name == "update" else self.client.post(url)
                self.assertEqual(response.status_code, 403)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, AgendaEvent.Status.SCHEDULED)

    def test_secretaria_nao_cria_compromisso(self):
        self.client.force_login(self.editor)
        response = self.client.get(reverse("agenda:create", kwargs={"case_pk": self.case.pk}))
        self.assertEqual(response.status_code, 403)

    def test_administrador_sem_vinculo_visualiza_mas_nao_altera(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("agenda:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Compromisso protegido")
        self.assertNotContains(response, reverse("agenda:update", kwargs={"pk": self.event.pk}))
        self.assertNotContains(response, reverse("agenda:confirm", kwargs={"pk": self.event.pk}))
        response = self.client.post(reverse("agenda:confirm", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 403)
        response = self.client.get(reverse("agenda:update", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 403)
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, AgendaEvent.Status.SCHEDULED)

    def test_advogado_responsavel_abre_edicao(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("agenda:update", kwargs={"pk": self.event.pk}))
        self.assertEqual(response.status_code, 200)
