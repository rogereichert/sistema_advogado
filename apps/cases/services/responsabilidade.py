"""Transferência explícita, serializada e auditada de responsabilidade."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.accounts.models import User
from apps.cases.models import CaseHistory, CaseParticipant, CaseResponsibilityTransfer, LegalCase


def pode_transferir_responsabilidade(usuario, caso):
    return bool(
        usuario.is_authenticated and usuario.is_active and (
            usuario.perfil == User.Perfil.ADMIN or (
                usuario.perfil == User.Perfil.LAWYER and caso.responsavel_id == usuario.pk
            )
        )
    )


def transferir_responsabilidade(*, caso_id, autor, novo_responsavel_id, responsavel_esperado_id, justificativa):
    """Confere o estado sob lock; grava mudança e dois registros em uma transação."""
    with transaction.atomic():
        caso = LegalCase.objects.select_for_update().get(pk=caso_id)
        if not pode_transferir_responsabilidade(autor, caso):
            raise PermissionDenied("Sem permissão para transferir a responsabilidade.")
        if caso.responsavel_id != responsavel_esperado_id:
            raise ValidationError("O responsável foi alterado. Atualize a página e tente novamente.")
        justificativa = (justificativa or "").strip()
        if not justificativa or len(justificativa) > 2000:
            raise ValidationError("Informe uma justificativa de até 2000 caracteres.")
        try:
            novo = User.objects.get(pk=novo_responsavel_id, is_active=True, perfil=User.Perfil.LAWYER, habilitado_como_advogado=True)
        except (User.DoesNotExist, ValueError, TypeError):
            raise ValidationError("Selecione um advogado ativo e habilitado.")
        if novo.pk == caso.responsavel_id:
            raise ValidationError("O advogado selecionado já é responsável.")
        anterior = caso.responsavel
        # Um responsável não deve manter um vínculo redundante de participante.
        CaseParticipant.objects.filter(caso=caso, usuario=novo).delete()
        caso.responsavel = novo
        caso.save(update_fields=["responsavel", "atualizado_em"])
        registro = CaseResponsibilityTransfer.objects.create(
            caso=caso, responsavel_anterior=anterior, novo_responsavel=novo,
            realizado_por=autor, justificativa=justificativa,
        )
        CaseHistory.objects.create(
            caso=caso, usuario=autor, titulo="Responsabilidade transferida",
            descricao=f"De {anterior or 'Não atribuído'} para {novo}. Justificativa: {justificativa}",
        )
        return registro
