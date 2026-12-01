from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase


class ClienteCasosVisiveisTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def criar_usuario(nome, cpf):
            return User.objects.create_user(username=nome, password="Teste123!", cpf=cpf,
                                            email=f"{nome}@example.test", perfil=User.Perfil.LAWYER)
        cls.responsavel = criar_usuario("cliente_owner", "95200000001")
        cls.outro = criar_usuario("cliente_outro", "95200000002")
        cls.leitor = criar_usuario("cliente_leitor", "95200000003")
        cls.cliente = Client.objects.create(nome_completo="Cliente sigiloso", cpf="95200000004")
        status = CaseStatus.objects.create(nome="Em análise sigilosa")
        cls.caso = LegalCase.objects.create(cliente=cls.cliente, status=status,
                                            titulo="Causa sigilosa XYZ", descricao="Confidencial",
                                            responsavel=cls.responsavel)

    def test_cliente_nao_revela_causa_de_outro_advogado(self):
        self.client.force_login(self.outro)
        response = self.client.get(reverse("clients:detail", args=[self.cliente.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Causa sigilosa XYZ")
        self.assertEqual(response.context["active_cases_count"], 0)
        self.assertEqual(len(response.context["cases"]), 0)

    def test_responsavel_ve_causa_na_ficha(self):
        self.client.force_login(self.responsavel)
        response = self.client.get(reverse("clients:detail", args=[self.cliente.pk]))
        self.assertContains(response, "Causa sigilosa XYZ")

    def test_somente_leitura_ve_causa_sem_controles_de_edicao(self):
        CaseParticipant.objects.create(caso=self.caso, usuario=self.leitor,
                                       papel=CaseParticipant.Role.READ_ONLY)
        self.client.force_login(self.leitor)
        response = self.client.get(reverse("cases:detail", args=[self.caso.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["pode_editar_caso"])
        self.assertNotContains(response, 'data-movement-modal-open')
        self.assertNotContains(response, 'data-agenda-modal-open')
        self.assertNotContains(response, 'data-case-modal-open')
        self.assertNotContains(response, reverse("documents:upload", args=[self.caso.pk]))
