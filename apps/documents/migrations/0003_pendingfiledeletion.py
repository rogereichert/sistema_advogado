from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("documents", "0002_requireddocument")]

    operations = [
        migrations.CreateModel(
            name="PendingFileDeletion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("arquivo", models.CharField(max_length=1024, unique=True)),
                ("criado_em", models.DateTimeField(auto_now_add=True)),
                ("tentativas", models.PositiveIntegerField(default=0)),
                ("ultimo_erro", models.TextField(blank=True)),
            ],
            options={"verbose_name": "Exclusão física pendente", "verbose_name_plural": "Exclusões físicas pendentes"},
        ),
    ]
