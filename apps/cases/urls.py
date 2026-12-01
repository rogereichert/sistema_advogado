from django.urls import path

from . import views


app_name = "cases"


urlpatterns = [
    path("<int:pk>/responsabilidade/transferir/", views.responsabilidade_transferir, name="responsabilidade_transferir"),
    path("<int:pk>/participantes/adicionar/", views.participante_adicionar, name="participante_adicionar"),
    path("<int:pk>/participantes/<int:participante_pk>/remover/", views.participante_remover, name="participante_remover"),
    path(
        "datajud/consultar/",
        views.datajud_consultar_processo,
        name="datajud_consultar",
    ),

    path(
        "novo/<int:client_pk>/",
        views.case_create,
        name="create",
    ),

    path(
        "<int:pk>/",
        views.case_detail,
        name="detail",
    ),

    path(
        "<int:pk>/editar/",
        views.case_update,
        name="update",
    ),

    path(
        "<int:pk>/movimentacoes/nova/",
        views.movement_create,
        name="movement_create",
    ),

    path(
        "",
        views.case_list,
        name="list",
    ),
]