from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    # Autenticação
    path(
        "",
        include("apps.accounts.urls"),
    ),

    # Administração Django
    path(
        "admin/",
        admin.site.urls,
    ),

    # Dashboard
    path(
        "",
        include("apps.core.urls"),
    ),

    # Clientes
    path(
        "clientes/",
        include("apps.clients.urls"),
    ),

    # Casos jurídicos
    path(
        "casos/",
        include("apps.cases.urls"),
    ),

    # Documentos
    path(
        "documentos/",
        include("apps.documents.urls"),
    ),

    # Agenda
    path(
        "agenda/",
        include("apps.agenda.urls"),
    ),

    # Notificações
    path(
        "notificacoes/",
        include("apps.notifications.urls"),
    ),

    path(
        "relatorios/", 
        include("apps.reports.urls")
    ),

]


# Arquivos jurídicos são privados. Não servir MEDIA_ROOT por rota pública,
# nem em DEBUG. Downloads passam por apps.documents.views.document_download.
