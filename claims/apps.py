"""
The claims app. After every migrate, it makes sure the Professors and FAO
groups exist with exactly their rights (roles.py).
"""
from django.apps import AppConfig
from django.db.models.signals import m2m_changed, post_migrate


class ClaimsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "claims"
    verbose_name = "Expense claims"

    def ready(self):
        from django.contrib.auth.models import User

        from .roles import create_groups, fao_members_get_back_office

        post_migrate.connect(create_groups, sender=self)
        m2m_changed.connect(fao_members_get_back_office, sender=User.groups.through)
