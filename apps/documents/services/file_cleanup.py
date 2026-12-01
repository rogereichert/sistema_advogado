import logging

from django.core.files.storage import default_storage
from django.db import transaction

from apps.documents.models import Document, PendingFileDeletion

logger = logging.getLogger(__name__)


def process_pending_deletion(pending_id):
    """Idempotent cleanup; never delete a file referenced by a live Document."""
    with transaction.atomic():
        pending = PendingFileDeletion.objects.select_for_update().filter(pk=pending_id).first()
        if pending is None:
            return "already_done"
        name = pending.arquivo
        if Document.objects.filter(arquivo=name).exists():
            pending.tentativas += 1
            pending.ultimo_erro = "Arquivo ainda referenciado por documento ativo; exclusão bloqueada."
            pending.save(update_fields=["tentativas", "ultimo_erro"])
            return "blocked"
        try:
            if default_storage.exists(name):
                default_storage.delete(name)
            if default_storage.exists(name):
                raise OSError("O arquivo permanece no armazenamento após exclusão")
        except Exception as exc:
            logger.exception("Exclusão física pendente falhou: id=%s", pending_id)
            pending.tentativas += 1
            pending.ultimo_erro = str(exc)[:4000]
            pending.save(update_fields=["tentativas", "ultimo_erro"])
            return "failed"
        pending.delete()
        return "deleted"
