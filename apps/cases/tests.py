from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase
from apps.cases.services.access import (
    casos_visiveis_para,
    usuario_pode_editar_caso,
)


class CaseAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="owner", password="Testpass123!", cpf="11111111111", email="owner@example.test")
        cls.editor = User.objects.create_user(username="editor", password="Testpass123!", cpf="22222222222", email="editor@example.test")
        cls.reader = User.objects.create_user(username="reader", password="Testpass123!", cpf="33333333333", email="reader@example.test")
        cls.stranger = User.objects.create_user(username="stranger", password="Testpass123!", cpf="44444444444", email="stranger@example.test")
        cls.client_record = Client.objects.create(nome_completo="Cliente Teste", cpf="12345678901")
        cls.status = CaseStatus.objects.create(nome="Em andamento")
        cls.case = LegalCase.objects.create(cliente=cls.client_record, status=cls.status, titulo="Caso protegido", descricao="Teste", responsavel=cls.owner)
        CaseParticipant.objects.create(caso=cls.case, usuario=cls.editor, papel=CaseParticipant.Role.COLLABORATOR)
        CaseParticipant.objects.create(caso=cls.case, usuario=cls.reader, papel=CaseParticipant.Role.READ_ONLY)

    def test_visibilidade_por_vinculo(self):
        for user in (self.owner, self.editor, self.reader):
            self.assertTrue(casos_visiveis_para(user).filter(pk=self.case.pk).exists())
        self.assertFalse(casos_visiveis_para(self.stranger).filter(pk=self.case.pk).exists())

    def test_permissao_de_edicao(self):
        self.assertTrue(usuario_pode_editar_caso(self.owner, self.case))
        self.assertTrue(usuario_pode_editar_caso(self.editor, self.case))
        self.assertFalse(usuario_pode_editar_caso(self.reader, self.case))
        self.assertFalse(usuario_pode_editar_caso(self.stranger, self.case))

    def test_usuario_sem_vinculo_recebe_404(self):
        self.client.force_login(self.stranger)
        for name in ("cases:detail", "cases:update", "cases:movement_create"):
            with self.subTest(view=name):
                response = self.client.get(reverse(name, kwargs={"pk": self.case.pk}))
                self.assertEqual(response.status_code, 404)

    def test_somente_leitura_nao_pode_editar(self):
        self.client.force_login(self.reader)
        for name in ("cases:update", "cases:movement_create"):
            with self.subTest(view=name):
                response = self.client.get(reverse(name, kwargs={"pk": self.case.pk}))
                self.assertEqual(response.status_code, 403)

    def test_inativo_nao_enxerga_casos(self):
        self.owner.is_active = False
        self.owner.save(update_fields=["is_active"])
        self.assertFalse(casos_visiveis_para(self.owner).exists())

    def test_listagem_nao_exibe_caso_de_terceiro(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("cases:list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Caso protegido")

    def test_responsavel_nao_acessa_processo_atribuido_a_outro(self):
        outro = LegalCase.objects.create(
            cliente=self.client_record,
            status=self.status,
            titulo="Processo exclusivo de outro advogado",
            descricao="Teste de isolamento",
            responsavel=self.stranger,
        )
        self.client.force_login(self.owner)
        self.assertFalse(casos_visiveis_para(self.owner).filter(pk=outro.pk).exists())
        for name in ("cases:detail", "cases:update", "cases:movement_create"):
            with self.subTest(view=name):
                response = self.client.get(reverse(name, kwargs={"pk": outro.pk}))
                self.assertEqual(response.status_code, 404)

    def test_leitor_nao_pode_enviar_post_para_edicao(self):
        self.client.force_login(self.reader)
        for name in ("cases:update", "cases:movement_create"):
            with self.subTest(view=name):
                response = self.client.post(
                    reverse(name, kwargs={"pk": self.case.pk}), {}
                )
                self.assertEqual(response.status_code, 403)

    def test_terceiro_nao_pode_enviar_post_para_edicao(self):
        self.client.force_login(self.stranger)
        for name in ("cases:update", "cases:movement_create"):
            with self.subTest(view=name):
                response = self.client.post(
                    reverse(name, kwargs={"pk": self.case.pk}), {}
                )
                self.assertEqual(response.status_code, 404)
