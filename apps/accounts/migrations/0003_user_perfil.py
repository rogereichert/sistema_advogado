from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_user_habilitado_como_advogado")]

    operations = [
        migrations.AddField(
            model_name="user",
            name="perfil",
            field=models.CharField(
                max_length=20,
                choices=[
                    ("NAO_DEFINIDO", "Não definido"),
                    ("ADMIN", "Administrador"),
                    ("LAWYER", "Advogado"),
                    ("SECRETARY", "Secretária"),
                ],
                default="NAO_DEFINIDO",
                verbose_name="Perfil funcional",
            ),
        ),
    ]
