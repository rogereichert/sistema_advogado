from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.notifications.services import sync_pending_agenda_notifications


class Command(BaseCommand):
    help = "Sincroniza notificações vencidas da agenda fora das requisições HTTP."

    def handle(self, *args, **options):
        User = get_user_model()
        total_created = 0
        total_removed = 0
        total_users = 0
        for usuario in User.objects.filter(is_active=True).iterator():
            result = sync_pending_agenda_notifications(usuario)
            total_users += 1
            total_created += result["created"]
            total_removed += result["removed"]
        self.stdout.write(self.style.SUCCESS(
            f"Sincronização concluída: {total_users} usuários ativos; "
            f"{total_created} criadas; {total_removed} removidas."
        ))
