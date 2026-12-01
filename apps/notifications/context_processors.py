from .models import Notification


def notifications_context(request):
    """Fornece dados do sino sem modificar o banco de dados.

    A sincronização das pendências da agenda é executada separadamente
    pelo comando ``sincronizar_notificacoes_agenda``.
    """
    if not request.user.is_authenticated:
        return {
            "notifications_unread_count": 0,
            "notifications_recent": Notification.objects.none(),
        }

    notifications = Notification.objects.filter(usuario=request.user)
    return {
        "notifications_unread_count": notifications.filter(lida=False).count(),
        "notifications_recent": notifications[:6],
    }
