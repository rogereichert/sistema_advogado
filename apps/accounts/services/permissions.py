"""Permissões funcionais do escritório, independentes de is_staff/is_superuser.

NAO_DEFINIDO mantém compatibilidade temporária com usuários legados;
não deve ser atribuído a novos membros da equipe após a implantação.
"""
from apps.accounts.models import User


def usuario_ativo(usuario):
    return bool(getattr(usuario, "is_authenticated", False) and getattr(usuario, "is_active", False))


def perfil_do_usuario(usuario):
    if not usuario_ativo(usuario):
        return None
    return getattr(usuario, "perfil", User.Perfil.NAO_DEFINIDO)


def pode_gerenciar_equipe(usuario):
    return perfil_do_usuario(usuario) == User.Perfil.ADMIN


def pode_gerenciar_atribuicoes(usuario):
    return pode_gerenciar_equipe(usuario)


def pode_editar_conteudo_juridico(usuario):
    return perfil_do_usuario(usuario) in (
        User.Perfil.ADMIN,
        User.Perfil.LAWYER,
        User.Perfil.NAO_DEFINIDO,  # Compatibilidade temporária com Sprint 1.
    )
