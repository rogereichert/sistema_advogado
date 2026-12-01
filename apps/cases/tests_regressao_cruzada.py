"""Regressao cruzada de perfis e autorizacao por processo (Sprint 2.3.4)."""
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.agenda.models import AgendaEvent
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase
from apps.clients.models import Client
from apps.documents.models import RequiredDocument


class RegressaoCruzadaPermissoesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.advogado = User.objects.create_user(username="cross_adv", password="Teste123!", cpf="94000000001", email="cross_adv@example.test", perfil=User.Perfil.LAWYER)
        cls.outro = User.objects.create_user(username="cross_other", password="Teste123!", cpf="94000000002", email="cross_other@example.test", perfil=User.Perfil.LAWYER)
        cls.secretaria = User.objects.create_user(username="cross_sec", password="Teste123!", cpf="94000000003", email="cross_sec@example.test", perfil=User.Perfil.SECRETARY)
        cls.admin = User.objects.create_user(username="cross_admin", password="Teste123!", cpf="94000000004", email="cross_admin@example.test", perfil=User.Perfil.ADMIN)
        cls.cliente = Client.objects.create(nome_completo="Cliente regressao cruzada", cpf="94000000005")
        cls.status = CaseStatus.objects.create(nome="Ativo regressao")
        cls.caso = LegalCase.objects.create(cliente=cls.cliente, status=cls.status, titulo="Caso confidencial regressao", descricao="Teste", responsavel=cls.advogado)
        CaseParticipant.objects.create(caso=cls.caso, usuario=cls.secretaria, papel=CaseParticipant.Role.COLLABORATOR)
        cls.documento = RequiredDocument.objects.create(caso=cls.caso, nome="Comprovante regressao")
        cls.evento = AgendaEvent.objects.create(caso=cls.caso, tipo="audiencia", titulo="Evento confidencial regressao", data=timezone.localdate() + timedelta(days=1), criado_por=cls.advogado)

    def test_administrador_sem_vinculo_leitura_sem_edicao(self):
        self.client.force_login(self.admin)
        rotas = [
            ("cases:detail", {"pk": self.caso.pk}, "get"),
            ("cases:update", {"pk": self.caso.pk}, "get"),
            ("documents:upload", {"case_pk": self.caso.pk}, "get"),
            ("documents:required_toggle", {"pk": self.documento.pk}, "post"),
            ("agenda:update", {"pk": self.evento.pk}, "get"),
            ("agenda:confirm", {"pk": self.evento.pk}, "post"),
            ("reports:client_dossier", {"client_pk": self.cliente.pk}, "get"),
        ]
        for rota, kwargs, metodo in rotas:
            with self.subTest(rota=rota):
                self.assertEqual(getattr(self.client, metodo)(reverse(rota, kwargs=kwargs)).status_code, 200 if rota in ("cases:detail", "reports:client_dossier") else 403)

    def test_advogado_sem_vinculo_bloqueado_em_todos_os_modulos(self):
        self.client.force_login(self.outro)
        for rota, kwargs in [
            ("cases:detail", {"pk": self.caso.pk}),
            ("documents:upload", {"case_pk": self.caso.pk}),
            ("agenda:update", {"pk": self.evento.pk}),
            ("reports:client_dossier", {"client_pk": self.cliente.pk}),
        ]:
            with self.subTest(rota=rota):
                self.assertEqual(self.client.get(reverse(rota, kwargs=kwargs)).status_code, 404)

    def test_secretaria_vinculada_consulta_mas_nao_altera(self):
        self.client.force_login(self.secretaria)
        self.assertEqual(self.client.get(reverse("cases:detail", kwargs={"pk": self.caso.pk})).status_code, 200)
        for rota, kwargs, metodo in [
            ("cases:update", {"pk": self.caso.pk}, "post"),
            ("documents:required_toggle", {"pk": self.documento.pk}, "post"),
            ("agenda:confirm", {"pk": self.evento.pk}, "post"),
            ("agenda:google_resend", {"pk": self.evento.pk}, "post"),
        ]:
            with self.subTest(rota=rota):
                self.assertEqual(getattr(self.client, metodo)(reverse(rota, kwargs=kwargs), {}).status_code, 403)
        self.documento.refresh_from_db()
        self.evento.refresh_from_db()
        self.assertFalse(self.documento.recebido)
        self.assertEqual(self.evento.status, AgendaEvent.Status.SCHEDULED)

    def test_remover_participacao_revoga_acesso_em_todos_os_modulos(self):
        self.client.force_login(self.secretaria)
        self.assertEqual(self.client.get(reverse("cases:detail", kwargs={"pk": self.caso.pk})).status_code, 200)
        CaseParticipant.objects.filter(caso=self.caso, usuario=self.secretaria).delete()
        for rota, kwargs in [
            ("cases:detail", {"pk": self.caso.pk}),
            ("documents:upload", {"case_pk": self.caso.pk}),
            ("agenda:update", {"pk": self.evento.pk}),
            ("reports:client_dossier", {"client_pk": self.cliente.pk}),
        ]:
            with self.subTest(rota=rota):
                self.assertEqual(self.client.get(reverse(rota, kwargs=kwargs)).status_code, 404)

    def test_advogado_responsavel_preserva_fluxos_autorizados(self):
        self.client.force_login(self.advogado)
        for rota, kwargs in [
            ("cases:detail", {"pk": self.caso.pk}),
            ("cases:update", {"pk": self.caso.pk}),
            ("documents:upload", {"case_pk": self.caso.pk}),
            ("agenda:update", {"pk": self.evento.pk}),
        ]:
            with self.subTest(rota=rota):
                self.assertEqual(self.client.get(reverse(rota, kwargs=kwargs)).status_code, 200)
        with patch("apps.reports.views.ClientDossierPDF") as pdf_class:
            pdf_class.return_value.build.return_value = b"%PDF-test"
            response = self.client.get(reverse("reports:client_dossier", kwargs={"client_pk": self.cliente.pk}))
        self.assertEqual(response.status_code, 200)
