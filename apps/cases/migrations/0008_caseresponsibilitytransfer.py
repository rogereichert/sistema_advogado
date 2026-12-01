from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("cases", "0007_caseparticipant"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CaseResponsibilityTransfer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("justificativa", models.TextField()),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("caso", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transferencias_responsabilidade", to="cases.legalcase")),
                ("responsavel_anterior", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="transferencias_saida", to=settings.AUTH_USER_MODEL)),
                ("novo_responsavel", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transferencias_entrada", to=settings.AUTH_USER_MODEL)),
                ("realizado_por", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transferencias_realizadas", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-criado_em", "-pk"], "verbose_name": "Transferência de responsabilidade", "verbose_name_plural": "Transferências de responsabilidade"},
        ),
    ]
