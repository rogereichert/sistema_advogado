from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.contrib.auth.models import AnonymousUser

from apps.notifications.context_processors import notifications_context
from apps.notifications.models import Notification


class NotificationsContextReadOnlyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="notificacoes_teste", password="senha_teste",
            nome_completo="Teste Notificações", cpf="999.111.222-33",
            email="notificacoes_teste@example.com",
        )
        self.factory = RequestFactory()

    @patch("apps.notifications.services.sync_pending_agenda_notifications")
    def test_contexto_autenticado_nao_sincroniza(self, sync):
        request = self.factory.get("/")
        request.user = self.user
        result = notifications_context(request)
        self.assertEqual(result["notifications_unread_count"], 0)
        self.assertEqual(list(result["notifications_recent"]), [])
        sync.assert_not_called()

    @patch("apps.notifications.services.sync_pending_agenda_notifications")
    def test_contexto_anonimo_nao_sincroniza(self, sync):
        request = self.factory.get("/")
        request.user = AnonymousUser()
        result = notifications_context(request)
        self.assertEqual(result["notifications_unread_count"], 0)
        sync.assert_not_called()

    def test_contexto_nao_cria_nem_remove_notificacoes(self):
        Notification.objects.create(
            usuario=self.user, titulo="Existente", tipo=Notification.Type.SYSTEM,
            lida=False, chave="system:existing:notification-test",
        )
        request = self.factory.get("/")
        request.user = self.user
        with self.assertNumQueries(2):
            result = notifications_context(request)
            self.assertEqual(result["notifications_unread_count"], 1)
            self.assertEqual(len(list(result["notifications_recent"])), 1)
        self.assertEqual(Notification.objects.count(), 1)


class SyncAgendaCommandTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.active = User.objects.create_user(
            username="sync_active", password="senha_teste",
            nome_completo="Usuário Ativo", cpf="999.111.222-34",
            email="sync_active@example.com",
        )
        self.inactive = User.objects.create_user(
            username="sync_inactive", password="senha_teste",
            nome_completo="Usuário Inativo", cpf="999.111.222-35",
            email="sync_inactive@example.com", is_active=False,
        )

    @patch("apps.notifications.management.commands.sincronizar_notificacoes_agenda.sync_pending_agenda_notifications")
    def test_comando_sincroniza_apenas_usuarios_ativos(self, sync):
        sync.return_value = {"created": 2, "removed": 1}
        output = StringIO()
        call_command("sincronizar_notificacoes_agenda", stdout=output)
        sync.assert_called_once()
        self.assertEqual(sync.call_args.args[0].pk, self.active.pk)
        self.assertIn("2 criadas; 1 removidas", output.getvalue())
