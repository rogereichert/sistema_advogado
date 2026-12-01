
from django.db.models import Q

from apps.cases.models import CaseParticipant, LegalCase
from apps.accounts.models import User
from apps.accounts.services.permissions import pode_editar_conteudo_juridico


def casos_visiveis_para(usuario):
    """
    Retorna apenas os processos acessíveis ao usuário.

    Acesso concedido ao responsável principal ou a um
    participante explicitamente autorizado.
    """
    if not usuario.is_authenticated or not usuario.is_active:
        return LegalCase.objects.none()

    if usuario.perfil == User.Perfil.ADMIN:
        return LegalCase.objects.all()

    return LegalCase.objects.filter(
        Q(responsavel=usuario)
        | Q(participantes__usuario=usuario)
    ).distinct()


def usuario_pode_visualizar_caso(usuario, caso):
    """
    Verifica se o usuário pode consultar um processo.
    """
    if not usuario.is_authenticated or not usuario.is_active:
        return False

    return casos_visiveis_para(usuario).filter(
        pk=caso.pk
    ).exists()


def usuario_pode_editar_caso(usuario, caso):
    """
    Permite edição ao responsável ou colaborador ativo.
    """
    if not usuario.is_authenticated or not usuario.is_active:
        return False

    if not pode_editar_conteudo_juridico(usuario):
        return False

    if caso.responsavel_id == usuario.pk:
        return True

    return CaseParticipant.objects.filter(
        caso=caso,
        usuario=usuario,
        papel=CaseParticipant.Role.COLLABORATOR,
    ).exists()
