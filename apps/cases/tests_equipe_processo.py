from django.test import TestCase
from django.urls import reverse
from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseParticipant, CaseStatus, LegalCase


class EquipeProcessoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(name, cpf, perfil):
            return User.objects.create_user(
                username=name,
                password="Teste123!",
                cpf=cpf,
                email=f"{name}@example.test",
                perfil=perfil,
            )

        cls.owner = user("team_owner", "95100000001", User.Perfil.LAWYER)
        cls.other = user("team_other", "95100000002", User.Perfil.LAWYER)
        cls.secretary = user("team_sec", "95100000003", User.Perfil.SECRETARY)
        cls.admin = user("team_admin", "95100000004", User.Perfil.ADMIN)
        cls.outsider = user("team_out", "95100000005", User.Perfil.LAWYER)
        client = Client.objects.create(
            nome_completo="Cliente equipe", cpf="95100000006"
        )
        status = CaseStatus.objects.create(nome="Em análise equipe")
        cls.case = LegalCase.objects.create(
            cliente=client,
            status=status,
            titulo="Caso equipe",
            descricao="Teste",
            responsavel=cls.owner,
        )

    def add(self, actor, target, role):
        self.client.force_login(actor)
        return self.client.post(
            reverse("cases:participante_adicionar", args=[self.case.pk]),
            {"usuario_id": target.pk, "papel": role},
        )

    def test_responsavel_adiciona_advogado_colaborador(self):
        response = self.add(self.owner, self.other, "collaborator")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            CaseParticipant.objects.filter(
                caso=self.case, usuario=self.other, papel="collaborator"
            ).exists()
        )

    def test_nao_responsavel_nao_gerencia(self):
        self.assertEqual(
            self.add(self.outsider, self.other, "collaborator").status_code, 403
        )
        self.assertFalse(
            CaseParticipant.objects.filter(caso=self.case, usuario=self.other).exists()
        )

    def test_secretaria_nao_recebe_edicao_juridica(self):
        self.assertEqual(
            self.add(self.owner, self.secretary, "collaborator").status_code, 403
        )
        self.assertEqual(
            self.add(self.owner, self.secretary, "read_only").status_code, 302
        )

    def test_administrador_pode_ler_sem_editar_e_atribuir(self):
        self.assertEqual(
            self.add(self.admin, self.other, "collaborator").status_code, 302
        )
        self.client.force_login(self.admin)
        response = self.client.get(reverse("cases:detail", args=[self.case.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["pode_editar_caso"])
        self.assertEqual(
            self.client.get(reverse("cases:update", args=[self.case.pk])).status_code,
            403,
        )

    def test_remocao_revoga_acesso(self):
        self.add(self.owner, self.other, "collaborator")
        participante = CaseParticipant.objects.get(caso=self.case, usuario=self.other)
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("cases:participante_remover", args=[self.case.pk, participante.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.other)

        response = self.client.get(
            reverse("cases:detail", args=[self.case.pk])
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            reverse("cases:update", args=[self.case.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_nao_aceita_participante_responsavel(self):
        self.assertEqual(self.add(self.owner, self.owner, "read_only").status_code, 403)
