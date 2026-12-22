"""Helpers for the copy_database and check_database commands: extra database connections
from URLs, the models that hold the app's data, and copying them between databases."""

import dj_database_url
from django.apps import apps
from django.contrib.auth.models import Permission
from django.core.management.color import no_style
from django.core.serializers import sort_dependencies
from django.db import connections, transaction

# Rebuilt by `migrate` on the target (content types, permissions) or not worth moving
# (login sessions, which only log people out; the admin's change log).
SKIPPED_APPS = {'contenttypes', 'sessions', 'admin'}
BATCH_SIZE = 500


def add_database(alias, url):
    """Registers a connection named `alias` for a database URL (postgres://, sqlite:///)."""
    config = dj_database_url.parse(url)
    # configure_settings fills in Django's defaults; it insists on a "default" entry.
    connections.settings[alias] = connections.configure_settings({'default': config})['default']
    return connections[alias]


def remove_database(alias):
    if alias in connections.settings:
        connections[alias].close()
        del connections[alias]
        del connections.settings[alias]


def app_models():
    """The models holding the app's data, each after the models it points to."""
    by_app = {}
    for model in apps.get_models(include_auto_created=True):
        meta = model._meta
        if meta.app_label in SKIPPED_APPS or meta.proxy or not meta.managed:
            continue
        if model is Permission:
            continue
        by_app.setdefault(meta.app_config, []).append(model)
    return sort_dependencies(list(by_app.items()), allow_cycles=True)


def row_counts(alias):
    """{table name: rows} for the app's tables on a connection."""
    return {m._meta.db_table: m._base_manager.using(alias).count() for m in app_models()}


def has_data(alias):
    return any(row_counts(alias).values())


def _permission_ids(source, target):
    """Maps permission ids on the source to the same permission's id on the target."""

    def by_key(alias):
        return {
            (p.content_type.app_label, p.content_type.model, p.codename): p.pk
            for p in Permission.objects.using(alias).select_related('content_type')
        }

    target_ids = by_key(target)
    return {pk: target_ids.get(key) for key, pk in by_key(source).items()}


def copy_data(source, target, *, replace=False, log=lambda message: None):
    """Copies every row of the app's tables from `source` to `target`, keeping ids (and so
    password hashes, which are just a column). Runs in one transaction on the target.
    With `replace`, the target's rows in those tables are deleted first."""
    models = app_models()
    permission_ids = _permission_ids(source, target)
    copied = {}
    with transaction.atomic(using=target):
        if replace:
            for model in reversed(models):
                model._base_manager.using(target).all().delete()
        for model in models:
            fields = [f.attname for f in model._meta.concrete_fields]
            permission_fields = [
                f.attname
                for f in model._meta.concrete_fields
                if f.is_relation and f.related_model is Permission
            ]
            rows = model._base_manager.using(source).order_by('pk').values_list(*fields)
            batch, count = [], 0
            for row in rows.iterator(chunk_size=BATCH_SIZE):
                values = dict(zip(fields, row, strict=True))
                for name in permission_fields:
                    values[name] = permission_ids.get(values[name])
                if any(values[name] is None for name in permission_fields):
                    continue  # a permission the target doesn't have
                batch.append(model(**values))
                if len(batch) == BATCH_SIZE:
                    model._base_manager.using(target).bulk_create(batch)
                    count += len(batch)
                    batch = []
            if batch:
                model._base_manager.using(target).bulk_create(batch)
                count += len(batch)
            copied[model._meta.db_table] = count
            log(f'{model._meta.db_table}: {count}')
        # Rows were inserted with their ids, so PostgreSQL's id sequences must move past them.
        connection = connections[target]
        statements = connection.ops.sequence_reset_sql(no_style(), models)
        if statements:
            with connection.cursor() as cursor:
                for sql in statements:
                    cursor.execute(sql)
    return copied
