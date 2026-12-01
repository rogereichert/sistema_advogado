"""Regressão de integridade: alterações jurídicas e histórico são atômicos."""
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseHistory, CaseMovement, CaseStatus, LegalCase


class OperacoesAtomicasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.advogado = User.objects.create_user(
            username="advogado_atomicidade", password="Teste123!",
            cpf="98765432100", email="atomicidade@example.test",
            perfil=User.Perfil.LAWYER,
        )
        cls.cliente = Client.objects.create(
            nome_completo="Cliente Atomicidade", cpf="98765432101"
        )
        cls.status = CaseStatus.objects.create(nome="Em andamento - atomicidade")
        cls.caso = LegalCase.objects.create(
            cliente=cls.cliente, status=cls.status,
            titulo="Caso original", descricao="Descrição original",
            responsavel=cls.advogado,
        )

    def setUp(self):
        self.client.force_login(self.advogado)

    def test_movimentacao_e_historico_criados_juntos(self):
        resposta = self.client.post(
            reverse("cases:movement_create", kwargs={"pk": self.caso.pk}),
            {"titulo": "Audiência realizada", "descricao": "Resultado da audiência"},
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(CaseMovement.objects.filter(caso=self.caso, titulo="Audiência realizada").exists())
        self.assertTrue(CaseHistory.objects.filter(caso=self.caso, titulo="Audiência realizada").exists())

    def test_falha_no_historico_reverte_movimentacao(self):
        with patch("apps.cases.views.CaseHistory.objects.create", side_effect=RuntimeError("Falha simulada")):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    reverse("cases:movement_create", kwargs={"pk": self.caso.pk}),
                    {"titulo": "Não persistir", "descricao": "Teste de rollback"},
                )
        self.assertFalse(CaseMovement.objects.filter(caso=self.caso, titulo="Não persistir").exists())

    def test_falha_no_historico_reverte_criacao_de_caso(self):
        quantidade_antes = LegalCase.objects.count()
        with patch("apps.cases.views.CaseHistory.objects.create", side_effect=RuntimeError("Falha simulada")):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    reverse("cases:create", kwargs={"client_pk": self.cliente.pk}),
                    {"titulo": "Não persistir criação", "status": self.status.pk, "descricao": "Teste"},
                )
        self.assertEqual(LegalCase.objects.count(), quantidade_antes)
