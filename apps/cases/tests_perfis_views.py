from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseStatus, LegalCase


class CriacaoProcessosPorPerfilTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cliente = Client.objects.create(nome_completo="Cliente Perfis", cpf="55544433322")
        cls.status = CaseStatus.objects.create(nome="Aberto Perfis")
        cls.secretaria = User.objects.create_user(username="sec_view", cpf="90000000001", email="secview@example.test", password="Teste123!", perfil=User.Perfil.SECRETARY)
        cls.advogado = User.objects.create_user(username="law_view", cpf="90000000002", email="lawview@example.test", password="Teste123!", perfil=User.Perfil.LAWYER)
        cls.admin = User.objects.create_user(username="adm_view", cpf="90000000003", email="admview@example.test", password="Teste123!", perfil=User.Perfil.ADMIN)

    def test_secretaria_nao_abre_formulario_nem_cria_processo(self):
        self.client.force_login(self.secretaria)
        url = reverse("cases:create", kwargs={"client_pk": self.cliente.pk})
        for metodo in (self.client.get, self.client.post):
            with self.subTest(metodo=metodo.__name__):
                resposta = metodo(url, {})
                self.assertEqual(resposta.status_code, 403)
        self.assertEqual(LegalCase.objects.count(), 0)

    def test_advogado_pode_abrir_formulario(self):
        self.client.force_login(self.advogado)
        resposta = self.client.get(reverse("cases:create", kwargs={"client_pk": self.cliente.pk}))
        self.assertEqual(resposta.status_code, 200)

    def test_administrador_pode_abrir_formulario(self):
        self.client.force_login(self.admin)
        resposta = self.client.get(reverse("cases:create", kwargs={"client_pk": self.cliente.pk}))
        self.assertEqual(resposta.status_code, 200)
