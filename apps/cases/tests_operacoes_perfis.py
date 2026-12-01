"""Regressão funcional das operações jurídicas e documentais.

Os endpoints já delegam a autorização por objeto ao serviço
apps/cases/services/access.py; estes testes garantem a integração.
"""

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase
from apps.documents.models import RequiredDocument


class OperacoesPorPerfilTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.advogado = User.objects.create_user(
            username="adv_operacoes",
            cpf="93000000001",
            email="adv_operacoes@example.test",
            password="Teste123!",
            perfil=User.Perfil.LAWYER,
        )
        cls.secretaria = User.objects.create_user(
            username="sec_operacoes",
            cpf="93000000002",
            email="sec_operacoes@example.test",
            password="Teste123!",
            perfil=User.Perfil.SECRETARY,
        )
        cls.admin = User.objects.create_user(
            username="admin_operacoes",
            cpf="93000000003",
            email="admin_operacoes@example.test",
            password="Teste123!",
            perfil=User.Perfil.ADMIN,
        )
        cls.outro_advogado = User.objects.create_user(
            username="outro_operacoes",
            cpf="93000000004",
            email="outro_operacoes@example.test",
            password="Teste123!",
            perfil=User.Perfil.LAWYER,
        )
        cls.cliente = Client.objects.create(
            nome_completo="Cliente de operações", cpf="93000000005"
        )
        cls.status = CaseStatus.objects.create(nome="Em andamento")
        cls.caso = LegalCase.objects.create(
            cliente=cls.cliente,
            status=cls.status,
            titulo="Processo controlado",
            descricao="Teste de perfis",
            responsavel=cls.advogado,
        )
        cls.documento_necessario = RequiredDocument.objects.create(
            caso=cls.caso, nome="RG"
        )
        CaseParticipant.objects.create(
            caso=cls.caso,
            usuario=cls.secretaria,
            papel=CaseParticipant.Role.COLLABORATOR,
        )

    def test_secretaria_colaboradora_pode_consultar_mas_nao_editar_processo(self):
        self.client.force_login(self.secretaria)
        self.assertEqual(
            self.client.get(
                reverse("cases:detail", kwargs={"pk": self.caso.pk})
            ).status_code,
            200,
        )
        for rota in ("cases:update", "cases:movement_create"):
            for metodo in ("get", "post"):
                with self.subTest(rota=rota, metodo=metodo):
                    resposta = getattr(self.client, metodo)(
                        reverse(rota, kwargs={"pk": self.caso.pk}), {}
                    )
                    self.assertEqual(resposta.status_code, 403)

    def test_secretaria_colaboradora_nao_altera_documentacao(self):
        self.client.force_login(self.secretaria)
        rotas = (
            ("documents:upload", {"case_pk": self.caso.pk}, "get"),
            ("documents:upload", {"case_pk": self.caso.pk}, "post"),
            ("documents:required_create", {"case_pk": self.caso.pk}, "get"),
            ("documents:required_create", {"case_pk": self.caso.pk}, "post"),
            ("documents:required_toggle", {"pk": self.documento_necessario.pk}, "post"),
            ("documents:required_delete", {"pk": self.documento_necessario.pk}, "post"),
        )
        for rota, kwargs, metodo in rotas:
            with self.subTest(rota=rota, metodo=metodo):
                resposta = getattr(self.client, metodo)(
                    reverse(rota, kwargs=kwargs), {}
                )
                self.assertEqual(resposta.status_code, 403)
        self.documento_necessario.refresh_from_db()
        self.assertFalse(self.documento_necessario.recebido)

    def test_advogado_responsavel_pode_abrir_formularios_de_edicao(self):
        self.client.force_login(self.advogado)
        rotas = (
            ("cases:update", {"pk": self.caso.pk}),
            ("cases:movement_create", {"pk": self.caso.pk}),
            ("documents:upload", {"case_pk": self.caso.pk}),
            ("documents:required_create", {"case_pk": self.caso.pk}),
        )
        for rota, kwargs in rotas:
            with self.subTest(rota=rota):
                self.assertEqual(
                    self.client.get(reverse(rota, kwargs=kwargs)).status_code, 200
                )

    def test_admin_sem_vinculo_tem_leitura_mas_nao_edicao(self):
        self.client.force_login(self.admin)
        for rota, kwargs in (
            ("cases:detail", {"pk": self.caso.pk}),
            ("cases:update", {"pk": self.caso.pk}),
            ("cases:movement_create", {"pk": self.caso.pk}),
            ("documents:upload", {"case_pk": self.caso.pk}),
            ("documents:required_create", {"case_pk": self.caso.pk}),
        ):
            with self.subTest(rota=rota):
                self.assertEqual(
                    self.client.get(reverse(rota, kwargs=kwargs)).status_code,
                    200 if rota == "cases:detail" else 403,
                )

    def test_advogado_sem_vinculo_nao_acessa_processo_de_outro(self):
        self.client.force_login(self.outro_advogado)
        for rota, kwargs in (
            ("cases:detail", {"pk": self.caso.pk}),
            ("cases:update", {"pk": self.caso.pk}),
            ("documents:upload", {"case_pk": self.caso.pk}),
        ):
            with self.subTest(rota=rota):
                self.assertEqual(
                    self.client.get(reverse(rota, kwargs=kwargs)).status_code, 404
                )
