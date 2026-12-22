from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connections
from django.db.migrations.executor import MigrationExecutor

from decks.dbtools import add_database, app_models, remove_database

CHECKED = 'check_database'


def describe(settings_dict):
    """Where a connection points, without its password: engine, user, host, port, name."""
    engine = settings_dict['ENGINE'].rsplit('.', 1)[-1]
    if engine == 'sqlite3':
        return f'SQLite file {settings_dict["NAME"]}'
    user = settings_dict.get('USER') or ''
    host = settings_dict.get('HOST') or 'localhost'
    port = settings_dict.get('PORT') or ''
    where = f'{user}@{host}' if user else host
    if port:
        where += f':{port}'
    ssl = (settings_dict.get('OPTIONS') or {}).get('sslmode')
    return f'{engine} {where}/{settings_dict["NAME"]}' + (f' (sslmode={ssl})' if ssl else '')


def server_version(connection):
    with connection.cursor() as cursor:
        if connection.vendor == 'postgresql':
            cursor.execute('SHOW server_version')
            return f'PostgreSQL {cursor.fetchone()[0]}'
        if connection.vendor == 'sqlite':
            cursor.execute('SELECT sqlite_version()')
            return f'SQLite {cursor.fetchone()[0]}'
    return connection.vendor  # pragma: no cover - only PostgreSQL and SQLite are used


class Command(BaseCommand):
    help = (
        'Show which database the app uses (host, never the password), its server version, '
        'whether every migration is applied and how many rows each app table has.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--url', metavar='URL',
            help='Check this database URL instead of the one in DATABASE_URL.',
        )

    def handle(self, *args, url=None, **options):
        alias = 'default'
        if url:
            add_database(CHECKED, url)
            alias = CHECKED
        try:
            self.report(connections[alias])
        except DatabaseError as exc:
            raise CommandError(f'Could not use the database: {exc}') from exc
        finally:
            if url:
                remove_database(CHECKED)

    def report(self, connection):
        self.stdout.write(f'Database: {describe(connection.settings_dict)}')
        self.stdout.write(f'Server:   {server_version(connection)}')

        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            names = ', '.join(f'{m.app_label}.{m.name}' for m, _ in pending)
            self.stdout.write(
                self.style.WARNING(f'Migrations: {len(pending)} not applied ({names})')
            )
        else:
            self.stdout.write(self.style.SUCCESS('Migrations: all applied'))

        tables = set(connection.introspection.table_names())
        self.stdout.write('Rows:')
        models = app_models()
        width = max(len(m._meta.db_table) for m in models)
        for model in models:
            table = model._meta.db_table
            rows = (
                model._base_manager.using(connection.alias).count()
                if table in tables
                else 'missing'
            )
            self.stdout.write(f'  {table:<{width}}  {rows:>8}')
