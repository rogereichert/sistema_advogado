from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .forms import LoginForm


class SystemLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@login_required
@require_POST
def logout_view(request):
    logout(request)

    return redirect("accounts:login")

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from apps.accounts.models import User
from apps.accounts.services.permissions import pode_gerenciar_equipe
from .forms import EquipeForm


def _exigir_admin(request):
    if not pode_gerenciar_equipe(request.user):
        raise PermissionDenied("Apenas administradores podem gerenciar a equipe.")


@login_required
def equipe_list(request):
    _exigir_admin(request)
    usuarios = User.objects.order_by("nome_completo", "username")
    return render(request, "accounts/equipe_list.html", {"usuarios": usuarios})


@login_required
def equipe_create(request):
    _exigir_admin(request)
    form = EquipeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            usuario = form.save(commit=False)
            usuario.is_staff = False
            usuario.is_superuser = False
            usuario.set_password(form.cleaned_data["senha"])
            usuario.save()
        return HttpResponseRedirect(reverse("accounts:equipe_list"))
    return render(request, "accounts/equipe_form.html", {"form": form, "criando": True})


@login_required
def equipe_update(request, pk):
    _exigir_admin(request)
    usuario = get_object_or_404(User, pk=pk)
    form = EquipeForm(request.POST or None, instance=usuario)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            # Serializa alterações administrativas no PostgreSQL.
            User.objects.select_for_update().filter(perfil=User.Perfil.ADMIN).order_by("pk").exists()
            usuario = User.objects.select_for_update().get(pk=pk)
            novo_perfil = form.cleaned_data["perfil"]
            novo_ativo = form.cleaned_data["is_active"]
            if usuario.pk == request.user.pk and (novo_perfil != User.Perfil.ADMIN or not novo_ativo):
                form.add_error(None, "Não é permitido retirar seu próprio acesso administrativo.")
            elif (usuario.perfil == User.Perfil.ADMIN and usuario.is_active
                  and (novo_perfil != User.Perfil.ADMIN or not novo_ativo)
                  and not User.objects.filter(perfil=User.Perfil.ADMIN, is_active=True).exclude(pk=pk).exists()):
                form.add_error(None, "O escritório deve manter ao menos um administrador ativo.")
            else:
                usuario = form.save(commit=False)
                senha = form.cleaned_data.get("senha")
                if senha:
                    usuario.set_password(senha)
                usuario.save()
                return HttpResponseRedirect(reverse("accounts:equipe_list"))
    return render(request, "accounts/equipe_form.html", {"form": form, "criando": False, "membro": usuario})
