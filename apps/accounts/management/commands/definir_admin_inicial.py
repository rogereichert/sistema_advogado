from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User


class Command(BaseCommand):
    help = "Define explicitamente o administrador inicial do escritório."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--confirmar-username", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        username = options["username"]
        if username != options["confirmar_username"]:
            raise CommandError("A confirmação não corresponde ao username informado.")

        try:
            usuario = User.objects.select_for_update().get(username=username)
        except User.DoesNotExist as exc:
            raise CommandError("Conta não encontrada.") from exc

        if not usuario.is_active or not usuario.is_superuser:
            raise CommandError("A conta deve estar ativa e ser superusuária.")

        if User.objects.exclude(pk=usuario.pk).filter(perfil=User.Perfil.ADMIN).exists():
            raise CommandError("Já existe outro administrador funcional. Operação cancelada.")

        if usuario.perfil == User.Perfil.ADMIN:
            self.stdout.write(self.style.SUCCESS("Esta conta já é administradora. Nenhuma alteração."))
            return

        if usuario.perfil != User.Perfil.NAO_DEFINIDO:
            raise CommandError("A conta já possui outro perfil. Operação cancelada.")

        usuario.perfil = User.Perfil.ADMIN
        usuario.save(update_fields=["perfil", "atualizado_em"])
        self.stdout.write(self.style.SUCCESS(f"Perfil ADMIN atribuído à conta '{username}'."))
