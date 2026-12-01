from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseStatus, LegalCase
from apps.cases.services.access import casos_visiveis_para, usuario_pode_editar_caso


class AdministradorLeituraTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="admin_read", password="Teste123!", cpf="95300000001", email="adminread@example.test", perfil=User.Perfil.ADMIN)
        cls.owner = User.objects.create_user(username="owner_read", password="Teste123!", cpf="95300000002", email="ownerread@example.test", perfil=User.Perfil.LAWYER)
        cls.other = User.objects.create_user(username="other_read", password="Teste123!", cpf="95300000003", email="otherread@example.test", perfil=User.Perfil.LAWYER)
        cls.client_record = Client.objects.create(nome_completo="Cliente leitura admin", cpf="95300000004")
        status = CaseStatus.objects.create(nome="Aberto leitura admin")
        cls.case = LegalCase.objects.create(cliente=cls.client_record, status=status, titulo="Caso leitura admin", descricao="Conteudo confidencial", responsavel=cls.owner)

    def test_admin_pode_ler_caso_sem_vinculo(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("cases:detail", args=[self.case.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["pode_editar_caso"])
        self.assertFalse(usuario_pode_editar_caso(self.admin, self.case))

    def test_admin_nao_pode_editar_caso_nem_movimentar(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("cases:update", args=[self.case.pk]), {}).status_code, 403)
        self.assertEqual(self.client.post(reverse("cases:movement_create", args=[self.case.pk]), {}).status_code, 403)

    def test_admin_enxerga_caso_na_ficha_do_cliente(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("clients:detail", args=[self.client_record.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.case, response.context["cases"])

    def test_advogado_sem_vinculo_permanece_bloqueado(self):
        self.client.force_login(self.other)
        self.assertFalse(casos_visiveis_para(self.other).filter(pk=self.case.pk).exists())
        self.assertEqual(self.client.get(reverse("cases:detail", args=[self.case.pk])).status_code, 404)
