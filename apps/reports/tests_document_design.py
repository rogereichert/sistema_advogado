from types import SimpleNamespace
from unittest import TestCase
from .pdf import ClientDossierPDF

class EmptyCases(list):
    def count(self):
        return len(self)

class DocumentDesignTests(TestCase):
    def test_client_only_pdf(self):
        fields = 'cpf rg carteira_trabalho titulo_eleitor estado_civil telefone email logradouro numero complemento bairro cidade uf cep'.split()
        client = SimpleNamespace(nome_completo='Cliente & família', **dict.fromkeys(fields, ''))
        pdf = ClientDossierPDF({'client': client, 'cases': EmptyCases(), 'options': {'sections': ['client']}})
        result = pdf.build()
        self.assertTrue(result.startswith(b'%PDF-'))
        self.assertTrue(result.rstrip().endswith(b'%%EOF'))
        self.assertFalse(pdf.design.internal)

    def test_internal_marker(self):
        pdf = ClientDossierPDF({'client': SimpleNamespace(nome_completo='Teste'), 'cases': EmptyCases(), 'options': {'sections': ['internal_notes']}})
        self.assertTrue(pdf.design.internal)
