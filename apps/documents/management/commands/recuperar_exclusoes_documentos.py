from django.core.management.base import BaseCommand

from apps.documents.models import PendingFileDeletion
from apps.documents.services.file_cleanup import process_pending_deletion


class Command(BaseCommand):
    help = "Repete exclusões físicas pendentes, sem remover arquivos ainda vinculados a documentos."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        limit = options["limit"]
        if limit < 1:
            raise ValueError("--limit deve ser maior que zero")
        ids = list(PendingFileDeletion.objects.order_by("pk").values_list("pk", flat=True)[:limit])
        if options["dry_run"]:
            self.stdout.write(f"Pendências identificadas: {len(ids)}. Nenhum arquivo alterado.")
            return
        results = {"deleted": 0, "already_done": 0, "blocked": 0, "failed": 0}
        for pending_id in ids:
            results[process_pending_deletion(pending_id)] += 1
        self.stdout.write("Recuperação: " + ", ".join(f"{key}={value}" for key, value in results.items()))
