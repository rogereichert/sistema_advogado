"""Regressao de isolamento de dados em dossies por perfil funcional."""
from unittest.mock import patch

from django.urls import reverse

from apps.accounts.models import User
from apps.reports.tests import BaseAccessTests


class DossierFunctionalRoleTests(BaseAccessTests):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.reader.perfil = User.Perfil.SECRETARY
        cls.reader.save(update_fields=["perfil"])
        cls.stranger.perfil = User.Perfil.ADMIN
        cls.stranger.save(update_fields=["perfil"])

    def test_secretaria_autorizada_consulta_dossie(self):
        self.client.force_login(self.reader)
        with patch("apps.reports.views.ClientDossierPDF") as pdf_class:
            pdf_class.return_value.build.return_value = b"%PDF-test"
            response = self.client.get(reverse("reports:client_dossier", kwargs={"client_pk": self.client_record.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")

    def test_administrador_sem_vinculo_consulta_dossie_em_leitura(self):
        self.client.force_login(self.stranger)
        with patch("apps.reports.views.ClientDossierPDF") as pdf_class:
            pdf_class.return_value.build.return_value = b"%PDF-test"
            response = self.client.get(reverse("reports:client_dossier", kwargs={"client_pk": self.client_record.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
