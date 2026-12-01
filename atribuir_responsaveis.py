
from django.contrib.auth import get_user_model
from django.db import transaction

from apps.cases.models import LegalCase


ATRIBUICOES = {
    1: 1,  # Processo 1 -> roger
    2: 1,  # Processo 2 -> roger
    3: 4,  # Processo 3 -> roger1
    4: 4,  # Processo 4 -> roger1
}

User = get_user_model()


def executar():
    with transaction.atomic():
        usuarios = User.objects.filter(
            pk__in=set(ATRIBUICOES.values()),
            is_active=True,
        )

        usuarios_por_id = {
            usuario.pk: usuario
            for usuario in usuarios
        }

        if set(usuarios_por_id) != set(
            ATRIBUICOES.values()
        ):
            raise ValueError(
                "Um ou mais responsáveis não existem "
                "ou estão inativos."
            )

        if (
            usuarios_por_id[1].username != "roger"
            or usuarios_por_id[4].username != "roger1"
        ):
            raise ValueError(
                "Os usuários não correspondem "
                "aos nomes confirmados."
            )

        processos = list(
            LegalCase.objects
            .select_for_update()
            .filter(pk__in=ATRIBUICOES)
            .order_by("pk")
        )

        if len(processos) != len(ATRIBUICOES):
            raise ValueError(
                "Nem todos os processos foram encontrados."
            )

        for processo in processos:
            usuario_id = ATRIBUICOES[processo.pk]

            if processo.responsavel_id not in (
                None,
                usuario_id,
            ):
                raise ValueError(
                    f"Processo {processo.pk} já possui "
                    "outro responsável. Operação cancelada."
                )

            processo.responsavel_id = usuario_id
            processo.save(
                update_fields=["responsavel"]
            )

        for processo in processos:
            processo.refresh_from_db(
                fields=["responsavel"]
            )

            if (
                processo.responsavel_id
                != ATRIBUICOES[processo.pk]
            ):
                raise ValueError(
                    "Falha na verificação da atribuição."
                )

        print("ATRIBUIÇÕES CONFIRMADAS:")
        for processo in processos:
            usuario = usuarios_por_id[
                processo.responsavel_id
            ]
            print(
                f"Processo {processo.pk} -> "
                f"{usuario.username}"
            )

    print("Transação concluída com sucesso.")


executar()
