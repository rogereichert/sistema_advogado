from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User


class GestaoEquipeTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="gestor", email="gestor@example.test", cpf="11111111111", nome_completo="Gestor", password="SenhaTeste123!", perfil=User.Perfil.ADMIN)
        self.lawyer = User.objects.create_user(username="adv", email="adv@example.test", cpf="22222222222", nome_completo="Advogado", password="SenhaTeste123!", perfil=User.Perfil.LAWYER, habilitado_como_advogado=True)
        self.client.force_login(self.admin)

    def test_admin_lista_equipe(self):
        self.assertEqual(self.client.get(reverse("accounts:equipe_list")).status_code, 200)

    def test_advogado_nao_gerencia_equipe(self):
        self.client.force_login(self.lawyer)
        self.assertEqual(self.client.get(reverse("accounts:equipe_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:equipe_create")).status_code, 403)

    def test_criacao_secretaria_sem_acesso_automatico(self):
        data = {"username": "secretaria", "nome_completo": "Secretária", "cpf": "33333333333", "email": "secretaria@example.test", "telefone": "", "perfil": User.Perfil.SECRETARY, "numero_oab": "", "uf_oab": "", "is_active": "on", "senha": "SenhaSeguraTeste123!"}
        response = self.client.post(reverse("accounts:equipe_create"), data)
        self.assertEqual(response.status_code, 302, response.context["form"].errors if response.status_code == 200 else "")
        usuario = User.objects.get(username="secretaria")
        self.assertTrue(usuario.check_password(data["senha"]))
        self.assertFalse(usuario.is_superuser)
        self.assertFalse(usuario.is_staff)

    def test_nao_desativa_propria_conta_admin(self):
        data = {"username": self.admin.username, "nome_completo": "Gestor", "cpf": self.admin.cpf, "email": self.admin.email, "perfil": User.Perfil.ADMIN}
        response = self.client.post(reverse("accounts:equipe_update", args=[self.admin.pk]), data)
        self.assertEqual(response.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_nao_remove_ultimo_admin(self):
        data = {"username": self.admin.username, "nome_completo": "Gestor", "cpf": self.admin.cpf, "email": self.admin.email, "perfil": User.Perfil.LAWYER, "habilitado_como_advogado": "on", "is_active": "on"}
        response = self.client.post(reverse("accounts:equipe_update", args=[self.admin.pk]), data)
        self.assertEqual(response.status_code, 200)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.perfil, User.Perfil.ADMIN)
