from django import forms
from django.contrib.auth.forms import AuthenticationForm


INPUT_CLASSES = (
    "block w-full rounded-xl border border-slate-200 "
    "bg-white px-4 py-3.5 text-sm text-slate-900 "
    "shadow-sm outline-none transition "
    "placeholder:text-slate-400 "
    "focus:border-amber-500 "
    "focus:ring-4 focus:ring-amber-500/10"
)


class LoginForm(AuthenticationForm):

    username = forms.CharField(
        label="Usuário",
        error_messages={
            "required": "Informe seu usuário.",
        },
        widget=forms.TextInput(
            attrs={
                "class": INPUT_CLASSES,
                "placeholder": "Digite seu usuário",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )

    password = forms.CharField(
        label="Senha",
        strip=False,
        error_messages={
            "required": "Informe sua senha.",
        },
        widget=forms.PasswordInput(
            attrs={
                "class": INPUT_CLASSES,
                "placeholder": "Digite sua senha",
                "autocomplete": "current-password",
            }
        ),
    )

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import User


class EquipeForm(forms.ModelForm):
    senha = forms.CharField(label="Senha inicial / nova senha", required=False,
                            widget=forms.PasswordInput(attrs={"class": INPUT_CLASSES, "autocomplete": "new-password"}))

    class Meta:
        model = User
        fields = ("username", "nome_completo", "cpf", "email", "telefone", "perfil",
                  "numero_oab", "uf_oab", "habilitado_como_advogado", "is_active")
        widgets = {name: forms.TextInput(attrs={"class": INPUT_CLASSES}) for name in
                   ("username", "nome_completo", "cpf", "email", "telefone", "numero_oab", "uf_oab")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["perfil"].choices = [
            (value, label) for value, label in User.Perfil.choices
            if value != User.Perfil.NAO_DEFINIDO
        ]
        if not self.instance.pk:
            self.fields["senha"].required = True
            self.fields["is_active"].initial = True

    def clean(self):
        data = super().clean()
        perfil = data.get("perfil")
        if perfil == User.Perfil.NAO_DEFINIDO:
            self.add_error("perfil", "Selecione um perfil funcional.")
        if perfil == User.Perfil.SECRETARY and data.get("habilitado_como_advogado"):
            self.add_error("habilitado_como_advogado", "Secretária não pode ser responsável jurídica.")
        if perfil == User.Perfil.LAWYER and not data.get("habilitado_como_advogado"):
            self.add_error("habilitado_como_advogado", "Habilite o advogado para assumir processos.")
        senha = data.get("senha")
        if senha:
            try:
                validate_password(senha, user=self.instance)
            except ValidationError as error:
                self.add_error("senha", error)
        return data
