from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.agenda.models import AgendaEvent
from apps.cases.models import CaseHistory, CaseParticipant, CaseStatus, LegalCase
from apps.clients.models import Client
from apps.documents.models import RequiredDocument


class WorkspaceAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for i, (name, role) in enumerate([
            ('owner', User.Perfil.LAWYER), ('other', User.Perfil.LAWYER),
            ('collab', User.Perfil.LAWYER), ('reader', User.Perfil.SECRETARY),
            ('admin', User.Perfil.ADMIN), ('empty', User.Perfil.LAWYER),
        ], 1):
            setattr(cls, name, User.objects.create_user(username='ws_'+name,
                password='Teste123!', cpf=f'950000000{i:02d}',
                email=f'ws_{name}@example.test', perfil=role))
        today = timezone.localdate()
        for i, (name, owner, status) in enumerate([
            ('visible', cls.owner, 'Em Análise'), ('hidden', cls.other, 'Em Processo')
        ], 1):
            customer = Client.objects.create(nome_completo='Cliente WS '+name, cpf=f'960000000{i:02d}')
            case = LegalCase.objects.create(cliente=customer, responsavel=owner,
                status=CaseStatus.objects.create(nome=status), titulo='Caso WS '+name, descricao='Teste')
            setattr(cls, name, case)
            RequiredDocument.objects.create(caso=case, nome='Documento WS '+name, recebido=False)
            CaseHistory.objects.create(caso=case, usuario=owner, titulo='Historico WS '+name)
            for suffix, kind, date in [('today','audiencia',today), ('deadline','prazo',today-timedelta(days=1)), ('overdue','audiencia',today-timedelta(days=1))]:
                AgendaEvent.objects.create(caso=case, tipo=kind, titulo=f'Evento WS {name} {suffix}', data=date, criado_por=owner)
        CaseParticipant.objects.create(caso=cls.visible, usuario=cls.collab, papel=CaseParticipant.Role.COLLABORATOR)
        CaseParticipant.objects.create(caso=cls.visible, usuario=cls.reader, papel=CaseParticipant.Role.READ_ONLY)

    def dashboard(self, user):
        self.client.force_login(user)
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)
        return response.context

    def assert_scope(self, context, cases):
        ids = {case.pk for case in cases}
        n = len(ids)
        for key, expected in {'total_clients':n, 'active_cases':n, 'total_cases':n,
            'waiting_document_cases':n, 'pending_documents_count':n,
            'today_events_count':n, 'today_commitments_count':n, 'today_deadlines_count':0,
            'overdue_agenda_count':2*n, 'overdue_deadlines_count':n,
            'overdue_commitments_count':n, 'attention_count':3*n}.items():
            with self.subTest(key=key):
                self.assertEqual(context[key], expected)
        self.assertEqual({item['case'].pk for item in context['attention_items']}, ids)
        self.assertEqual({item.caso_id for item in context['recent_activity']}, ids)
        self.assertEqual(sum(item['total'] for item in context['status_summary']), n)
        if n:
            self.assertIn(context['next_today_event'].caso_id, ids)
        else:
            self.assertIsNone(context['next_today_event'])

    def test_admin_all_cases(self):
        self.assert_scope(self.dashboard(self.admin), [self.visible, self.hidden])

    def test_owner(self):
        self.assert_scope(self.dashboard(self.owner), [self.visible])

    def test_collaborator(self):
        self.assert_scope(self.dashboard(self.collab), [self.visible])

    def test_other_owner(self):
        self.assert_scope(self.dashboard(self.other), [self.hidden])

    def test_reader(self):
        self.assert_scope(self.dashboard(self.reader), [self.visible])

    def test_documents(self):
        c = self.dashboard(self.owner)
        self.assertEqual(c['pending_documents_count'], 1)
        self.assertEqual([i['description'] for i in c['attention_items'] if i['kind']=='document'], ['Documento WS visible'])

    def test_history(self):
        self.assertEqual([i.titulo for i in self.dashboard(self.owner)['recent_activity']], ['Historico WS visible'])

    def test_today(self):
        c = self.dashboard(self.owner)
        self.assertEqual(c['today_events_count'], 1)
        self.assertEqual(c['next_today_event'].titulo, 'Evento WS visible today')

    def test_overdue(self):
        c = self.dashboard(self.owner)
        self.assertEqual(c['overdue_agenda_count'], 2)
        self.assertEqual({i['description'] for i in c['attention_items'] if i['kind']!='document'}, {'Evento WS visible deadline','Evento WS visible overdue'})

    def test_status_distribution(self):
        c = self.dashboard(self.owner)
        self.assertEqual(c['status_summary'], [{'status__nome':'Em Análise','total':1}])
        self.assertEqual(c['total_cases'], 1)

    def test_revocation_and_empty(self):
        self.assert_scope(self.dashboard(self.empty), [])
        self.assert_scope(self.dashboard(self.reader), [self.visible])
        CaseParticipant.objects.filter(caso=self.visible, usuario=self.reader).delete()
        self.assert_scope(self.dashboard(self.reader), [])

    def test_anonymous(self):
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('next=', response.url)
