from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.cases.models import CaseHistory, CaseParticipant, CaseResponsibilityTransfer, CaseStatus, LegalCase
from apps.cases.services.responsabilidade import transferir_responsabilidade


class TransferenciaResponsavelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        def user(nome, cpf, perfil, habilitado=False):
            return User.objects.create_user(username=nome, password="Teste123!", cpf=cpf,
                email=f"{nome}@example.test", perfil=perfil, habilitado_como_advogado=habilitado)
        cls.owner = user("transfer_owner", "99100000001", User.Perfil.LAWYER, True)
        cls.new = user("transfer_new", "99100000002", User.Perfil.LAWYER, True)
        cls.outsider = user("transfer_out", "99100000003", User.Perfil.LAWYER, True)
        cls.admin = user("transfer_admin", "99100000004", User.Perfil.ADMIN)
        cls.secretary = user("transfer_sec", "99100000005", User.Perfil.SECRETARY)
        cls.inactive = user("transfer_inactive", "99100000006", User.Perfil.LAWYER, True)
        cls.inactive.is_active = False
        cls.inactive.save(update_fields=["is_active"])
        client = Client.objects.create(nome_completo="Cliente transferência", cpf="99100000007")
        status = CaseStatus.objects.create(nome="Aberto transferência")
        cls.case = LegalCase.objects.create(cliente=client, status=status, titulo="Teste transferência",
            descricao="Conteúdo jurídico", responsavel=cls.owner)

    def transfer(self, actor, target=None, expected=None, reason="Redistribuição interna"):
        self.client.force_login(actor)
        return self.client.post(reverse("cases:responsabilidade_transferir", args=[self.case.pk]), {
            "novo_responsavel_id": (target or self.new).pk,
            "responsavel_esperado_id": self.owner.pk if expected is None else expected,
            "justificativa": reason,
        })

    def test_admin_transfere_sem_vinculo_e_audita(self):
        response = self.transfer(self.admin)
        self.assertEqual(response.status_code, 302)
        self.case.refresh_from_db()
        self.assertEqual(self.case.responsavel, self.new)
        audit = CaseResponsibilityTransfer.objects.get(caso=self.case)
        self.assertEqual((audit.responsavel_anterior, audit.novo_responsavel, audit.realizado_por),
                         (self.owner, self.new, self.admin))
        self.assertEqual(audit.justificativa, "Redistribuição interna")
        self.assertTrue(CaseHistory.objects.filter(caso=self.case, titulo="Responsabilidade transferida").exists())

    def test_responsavel_transfere(self):
        self.assertEqual(self.transfer(self.owner).status_code, 302)
        self.case.refresh_from_db()
        self.assertEqual(self.case.responsavel, self.new)

    def test_advogado_sem_vinculo_nao_descobre_processo(self):
        self.assertEqual(self.transfer(self.outsider).status_code, 404)
        self.assertFalse(CaseResponsibilityTransfer.objects.exists())

    def test_secretaria_nao_transfere(self):
        self.assertEqual(self.transfer(self.secretary).status_code, 404)

    def test_colaborador_nao_transfere(self):
        CaseParticipant.objects.create(caso=self.case, usuario=self.outsider, papel="collaborator")
        self.assertEqual(self.transfer(self.outsider).status_code, 403)

    def test_somente_leitura_nao_transfere(self):
        CaseParticipant.objects.create(caso=self.case, usuario=self.outsider, papel="read_only")
        self.assertEqual(self.transfer(self.outsider).status_code, 403)

    def test_destinatario_inativo_ou_sem_perfil_e_rejeitado(self):
        for target in (self.inactive, self.secretary, self.admin):
            self.assertEqual(self.transfer(self.owner, target).status_code, 302)
            self.case.refresh_from_db()
            self.assertEqual(self.case.responsavel, self.owner)
        self.assertFalse(CaseResponsibilityTransfer.objects.exists())

    def test_mesmo_responsavel_e_justificativa_vazia(self):
        self.transfer(self.owner, self.owner)
        self.transfer(self.owner, reason=" ")
        self.assertFalse(CaseResponsibilityTransfer.objects.exists())

    def test_rejeita_estado_obsoleto(self):
        self.transfer(self.admin, expected=999999)
        self.case.refresh_from_db()
        self.assertEqual(self.case.responsavel, self.owner)
        self.assertFalse(CaseResponsibilityTransfer.objects.exists())

    def test_antigo_responsavel_perde_acesso(self):
        self.transfer(self.admin)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("cases:detail", args=[self.case.pk])).status_code, 404)

    def test_antigo_responsavel_mantem_participacao_explicita(self):
        CaseParticipant.objects.create(caso=self.case, usuario=self.owner, papel="read_only")
        self.transfer(self.admin)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("cases:detail", args=[self.case.pk])).status_code, 200)

    def test_novo_responsavel_participante_nao_gera_duplicidade(self):
        CaseParticipant.objects.create(caso=self.case, usuario=self.new, papel="read_only")
        self.transfer(self.admin)
        self.assertFalse(CaseParticipant.objects.filter(caso=self.case, usuario=self.new).exists())

    def test_falha_na_auditoria_reverte_transferencia(self):
        with patch("apps.cases.services.responsabilidade.CaseResponsibilityTransfer.objects.create", side_effect=RuntimeError("falha")):
            with self.assertRaises(RuntimeError):
                transferir_responsabilidade(caso_id=self.case.pk, autor=self.admin,
                    novo_responsavel_id=self.new.pk, responsavel_esperado_id=self.owner.pk,
                    justificativa="Teste rollback")
        self.case.refresh_from_db()
        self.assertEqual(self.case.responsavel, self.owner)
        self.assertFalse(CaseHistory.objects.filter(titulo="Responsabilidade transferida").exists())

    def test_get_nao_modifica(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("cases:responsabilidade_transferir", args=[self.case.pk])).status_code, 405)
        self.assertFalse(CaseResponsibilityTransfer.objects.exists())

    def test_admin_permanece_sem_edicao_juridica(self):
        self.transfer(self.admin)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("cases:update", args=[self.case.pk])).status_code, 403)
