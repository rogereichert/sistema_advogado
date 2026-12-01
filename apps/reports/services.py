from apps.clients.models import Client
from apps.cases.services.access import casos_visiveis_para


class ClientDossierService:

    def __init__(self, client, usuario):
        self.client = client
        self.usuario = usuario

    def get_cases(self, case_ids=None):
        cases = (
            casos_visiveis_para(self.usuario).filter(cliente=self.client)
            .select_related("status")
            .prefetch_related(
                "historico",
                "movimentacoes",
                "documentos",
                "documentos_necessarios",
                "eventos",
            )
        )

        if case_ids:
            cases = cases.filter(
                pk__in=case_ids
            )

        return cases.all()

    def get_data(
        self,
        case_ids=None,
        sections=None,
        dossier_type="complete",
    ):
        cases = self.get_cases(
            case_ids=case_ids,
        )

        return {
            "client": self.client,
            "cases": cases,
            "options": {
                "case_ids": case_ids or [],
                "sections": sections or [],
                "dossier_type": dossier_type,
            },
        }