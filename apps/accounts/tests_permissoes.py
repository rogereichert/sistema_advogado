from django.test import TestCase
from apps.accounts.models import User
from apps.accounts.services.permissions import (
    pode_gerenciar_equipe, pode_gerenciar_atribuicoes,
    pode_editar_conteudo_juridico,
)


class PermissoesFuncionaisTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="adm23", cpf="92000000001", email="adm23@example.test",
            password="Teste123!", perfil=User.Perfil.ADMIN,
        )
        cls.advogado = User.objects.create_user(
            username="adv23", cpf="92000000002", email="adv23@example.test",
            password="Teste123!", perfil=User.Perfil.LAWYER,
        )
        cls.secretaria = User.objects.create_user(
            username="sec23", cpf="92000000003", email="sec23@example.test",
            password="Teste123!", perfil=User.Perfil.SECRETARY,
        )
        cls.legado = User.objects.create_user(
            username="leg23", cpf="92000000004", email="leg23@example.test",
            password="Teste123!",
        )

    def test_somente_admin_gerencia_equipe_e_atribuicoes(self):
        self.assertTrue(pode_gerenciar_equipe(self.admin))
        self.assertTrue(pode_gerenciar_atribuicoes(self.admin))
        for usuario in (self.advogado, self.secretaria, self.legado):
            self.assertFalse(pode_gerenciar_equipe(usuario))
            self.assertFalse(pode_gerenciar_atribuicoes(usuario))

    def test_secretaria_nao_edita_conteudo_juridico(self):
        self.assertFalse(pode_editar_conteudo_juridico(self.secretaria))
        self.assertTrue(pode_editar_conteudo_juridico(self.advogado))

    def test_usuario_inativo_nao_tem_privilegios(self):
        self.admin.is_active = False
        self.admin.save(update_fields=["is_active"])
        self.assertFalse(pode_gerenciar_equipe(self.admin))
        self.assertFalse(pode_editar_conteudo_juridico(self.admin))

    def test_legado_nao_recebe_privilegio_administrativo(self):
        self.assertFalse(pode_gerenciar_equipe(self.legado))
        self.assertTrue(pode_editar_conteudo_juridico(self.legado))
