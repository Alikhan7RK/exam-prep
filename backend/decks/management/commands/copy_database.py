from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from decks.dbtools import add_database, copy_data, has_data, remove_database, row_counts

SOURCE, TARGET = 'copy_source', 'copy_target'


class Command(BaseCommand):
    help = (
        'Copy all app data (users with their password hashes, settings, decks, cards, '
        'progress, stars and study history) from one database to another, keeping ids. '
        'Migrations run on the target first. Refuses a target that already has data '
        'unless --force, which replaces it.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--from', dest='source', required=True, metavar='URL',
            help='Database URL to copy from, e.g. postgresql://user:pass@host/db',
        )
        parser.add_argument(
            '--to', dest='target', required=True, metavar='URL',
            help='Database URL to copy to (add ?sslmode=require for Neon).',
        )
        parser.add_argument(
            '--force', action='store_true',
            help="Delete the target's app data first if it has any.",
        )
        parser.add_argument(
            '--dry-run', action='store_true',
            help='Only print how many rows each table has on the source; write nothing.',
        )

    def handle(self, *args, source, target, force, dry_run, **options):
        if source.strip() == target.strip():
            raise CommandError('--from and --to are the same database.')
        try:
            add_database(SOURCE, source)
            add_database(TARGET, target)
            if dry_run:
                self.dry_run()
                return
            self.stdout.write('Running migrations on the target...')
            call_command('migrate', database=TARGET, interactive=False, verbosity=0)
            replace = has_data(TARGET)
            if replace and not force:
                raise CommandError(
                    'The target database already has data. Nothing was copied; '
                    'run again with --force to replace it.'
                )
            copied = copy_data(SOURCE, TARGET, replace=replace, log=self.stdout.write)
        finally:
            remove_database(SOURCE)
            remove_database(TARGET)
        self.stdout.write(
            self.style.SUCCESS(f'Copied {sum(copied.values())} rows in {len(copied)} tables.')
        )

    def dry_run(self):
        counts = row_counts(SOURCE)
        width = max(len(table) for table in counts)
        for table, rows in counts.items():
            self.stdout.write(f'{table:<{width}}  {rows:>8}')
        self.stdout.write(
            f'Dry run: {sum(counts.values())} rows in {len(counts)} tables would be copied. '
            'Nothing was written.'
        )
