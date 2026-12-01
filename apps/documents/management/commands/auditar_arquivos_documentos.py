"""Auditoria somente leitura dos anexos do LexControl (armazenamento local)."""
from pathlib import Path

from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.core.files.storage import FileSystemStorage

from apps.documents.models import Document, PendingFileDeletion


class Command(BaseCommand):
    help = "Audita anexos sem alterar banco ou arquivos; arquivos sem vínculo são apenas candidatos."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=30, help="Máximo de exemplos por categoria")

    def handle(self, *args, **options):
        limit = options["limit"]
        if limit < 0:
            raise CommandError("--limit não pode ser negativo")
        if not isinstance(default_storage, FileSystemStorage):
            raise CommandError("Auditoria restrita a FileSystemStorage; nenhum arquivo foi alterado")
        root = Path(default_storage.location).resolve()
        if not root.is_dir():
            raise CommandError("MEDIA_ROOT não é um diretório válido")

        references = set(Document.objects.exclude(arquivo="").values_list("arquivo", flat=True))
        pending = set(PendingFileDeletion.objects.values_list("arquivo", flat=True))
        missing = sorted(name for name in references if not default_storage.exists(name))
        pending_present = sorted(name for name in pending if default_storage.exists(name))
        candidates = []
        skipped_symlinks = 0
        # Somente o diretório gerenciado por Document.upload_to; não examina outros uploads.
        clients_root = root / "clientes"
        if clients_root.is_dir() and not clients_root.is_symlink():
            import os
            for current, dirs, files in os.walk(clients_root, followlinks=False):
                current_path = Path(current)
                kept = []
                for directory in dirs:
                    if (current_path / directory).is_symlink():
                        skipped_symlinks += 1
                    else:
                        kept.append(directory)
                dirs[:] = kept
                for filename in files:
                    path = current_path / filename
                    if path.is_symlink():
                        skipped_symlinks += 1
                        continue
                    relative = path.relative_to(root).as_posix()
                    segments = relative.split("/")
                    # clientes/<id>/casos/<id>/documentos/<arquivo>
                    if len(segments) != 6 or segments[2] != "casos" or segments[4] != "documentos":
                        continue
                    if relative not in references and relative not in pending:
                        candidates.append(relative)
        candidates.sort()
        self.stdout.write("Auditoria somente leitura — nenhuma alteração realizada.")
        for label, names in (("Documentos com arquivo ausente", missing),
                             ("Exclusões pendentes com arquivo presente", pending_present),
                             ("Arquivos sem referência (candidatos; NÃO excluir automaticamente)", candidates)):
            self.stdout.write(f"{label}: {len(names)}")
            for name in names[:limit]:
                self.stdout.write(f"  {name}")
            if len(names) > limit:
                self.stdout.write(f"  ... mais {len(names) - limit} ocorrência(s)")
        self.stdout.write(f"Links simbólicos ignorados: {skipped_symlinks}")
        self.stdout.write("Aviso: uma auditoria isolada não prova que candidatos são órfãos; considere operações concorrentes e backups.")
