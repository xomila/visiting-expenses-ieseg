"""
BLOCK: Django's storage interface, backed by the StoredFile table.

Any FileField that uses this storage saves its files in the database, so
they survive Render's restarts. To move receipts to Supabase Storage later,
nothing in the code changes: only RECEIPTS_STORAGE in the settings.
"""
import mimetypes

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class DatabaseStorage(Storage):
    def _model(self):
        from .models import StoredFile  # imported late: the storage is created before the apps

        return StoredFile

    def _open(self, name, mode="rb"):
        row = self._model().objects.filter(name=name).only("content").first()
        if row is None:
            raise FileNotFoundError(f"No stored file called {name}")
        data = ContentFile(bytes(row.content), name=name)
        data.mode = mode
        return data

    def _save(self, name, content):
        if hasattr(content, "seek"):
            content.seek(0)
        data = content.read()
        if isinstance(data, str):
            data = data.encode()
        content_type = getattr(content, "content_type", "") or mimetypes.guess_type(name)[0] or ""
        self._model().objects.create(name=name, content=data, size=len(data), content_type=content_type)
        return name

    def exists(self, name):
        return self._model().objects.filter(name=name).exists()

    def delete(self, name):
        self._model().objects.filter(name=name).delete()

    def size(self, name):
        row = self._model().objects.filter(name=name).only("size").first()
        if row is None:
            raise FileNotFoundError(f"No stored file called {name}")
        return row.size

    def url(self, name):
        # Receipts are private: they are shown through a page that checks who is asking
        # (claims/views_receipts.py), never through a public address.
        raise NotImplementedError("Receipts have no public address.")

    def listdir(self, path):
        prefix = path.rstrip("/") + "/" if path else ""
        names = self._model().objects.filter(name__startswith=prefix).values_list("name", flat=True)
        dirs, files = set(), []
        for name in names:
            rest = name[len(prefix):]
            if "/" in rest:
                dirs.add(rest.split("/", 1)[0])
            else:
                files.append(rest)
        return sorted(dirs), sorted(files)
