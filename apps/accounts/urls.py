from django.urls import path

from . import views


app_name = "accounts"


urlpatterns = [
    path("equipe/", views.equipe_list, name="equipe_list"),
    path("equipe/novo/", views.equipe_create, name="equipe_create"),
    path("equipe/<int:pk>/editar/", views.equipe_update, name="equipe_update"),
    path(
        "login/",
        views.SystemLoginView.as_view(),
        name="login",
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout",
    ),
]