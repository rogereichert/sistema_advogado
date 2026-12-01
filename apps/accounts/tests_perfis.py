from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from apps.accounts.models import User


class AdministradorInicialTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="titular", email="titular@example.test", cpf="11111111111",
            password="SenhaTeste123!",
        )
        self.out = StringIO()

    def executar(self, username="titular", confirmar="titular"):
        call_command(
            "definir_admin_inicial", username=username,
            confirmar_username=confirmar, stdout=self.out,
        )

    def test_conta_antiga_nao_recebe_admin_automaticamente(self):
        self.assertEqual(self.admin.perfil, User.Perfil.NAO_DEFINIDO)

    def test_promocao_explicita_e_idempotente(self):
        self.executar()
        self.executar()
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.perfil, User.Perfil.ADMIN)

    def test_confirmacao_incorreta_e_bloqueada(self):
        with self.assertRaises(CommandError):
            self.executar(confirmar="outra")
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.perfil, User.Perfil.NAO_DEFINIDO)

    def test_usuario_comum_nao_pode_ser_promovido(self):
        User.objects.create_user(
            username="comum", email="comum@example.test", cpf="22222222222",
            password="SenhaTeste123!",
        )
        with self.assertRaises(CommandError):
            self.executar(username="comum", confirmar="comum")

    def test_superusuario_inativo_nao_pode_ser_promovido(self):
        self.admin.is_active = False
        self.admin.save(update_fields=["is_active"])
        with self.assertRaises(CommandError):
            self.executar()

    def test_nao_promove_segundo_administrador(self):
        self.executar()
        outro = User.objects.create_superuser(
            username="outro", email="outro@example.test", cpf="33333333333",
            password="SenhaTeste123!",
        )
        with self.assertRaises(CommandError):
            self.executar(username=outro.username, confirmar=outro.username)
