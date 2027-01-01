"""
BLOCK: a box for files, inside the database.

Render's free servers forget every file written on their disk when they
restart. The database does not forget, so receipts are kept in this table.
You never use it directly: Django's FileField talks to it through
filestore/storage.py.
"""
from django.db import models


class StoredFile(models.Model):
    name = models.CharField(max_length=255, unique=True)  # e.g. receipts/2026/12/3f2a....jpg
    content = models.BinaryField()
    size = models.PositiveIntegerField()
    content_type = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "stored file"

    def __str__(self):
        return f"{self.name} ({self.size // 1024} KB)"
