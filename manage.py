#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

# --- MARIADB COMPATIBILITY PATCHES ---
from django.db.backends.base.base import BaseDatabaseWrapper

# 1. Bypass the minimum database version engine check
BaseDatabaseWrapper.check_database_version_supported = lambda self: None

# 2. Force-strip the "RETURNING" clause from all SQL generation loops
from django.db.backends.mysql.features import DatabaseFeatures
DatabaseFeatures.can_return_columns_from_insert = property(lambda self: False)
DatabaseFeatures.can_return_rows_from_bulk_insert = property(lambda self: False)
# -------------------------------------

def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'acculedger.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()