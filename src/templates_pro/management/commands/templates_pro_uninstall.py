"""Remove everything the package keeps outside its own code, before `pip uninstall`.

Run it while "templates_pro" is still in INSTALLED_APPS:

    python manage.py templates_pro_uninstall                # asks for confirmation
    python manage.py templates_pro_uninstall --keep-files   # leave the generated files in storage
    python manage.py templates_pro_uninstall --noinput      # no question (scripts, CI)

It deletes the stored files of generated documents, drops the package's tables,
and removes its content types, permissions and cache entries. Nothing can be undone.
"""

from __future__ import annotations

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import DEFAULT_DB_ALIAS, connections
from django.db.migrations.executor import MigrationExecutor

APP_LABEL = "templates_pro"


class Command(BaseCommand):
    help = ("Delete the package's data before uninstalling it: generated files, database "
            "tables, content types and permissions.")

    def add_arguments(self, parser):
        parser.add_argument("--noinput", "--no-input", action="store_false", dest="interactive",
                            help="Do not ask for confirmation")
        parser.add_argument("--keep-files", action="store_true",
                            help="Leave the files of generated documents in storage")
        parser.add_argument("--database", default=DEFAULT_DB_ALIAS,
                            help='Database to clean. Defaults to "default".')

    def handle(self, *args, interactive=True, keep_files=False, database=DEFAULT_DB_ALIAS,
               verbosity=1, **options):
        from templates_pro.models import (
            DocumentTemplate,
            GeneratedDocument,
            SiteConstant,
            TemplateBlock,
        )

        connection = connections[database]
        models = [DocumentTemplate, TemplateBlock, SiteConstant, GeneratedDocument]
        tables = set(connection.introspection.table_names())
        has_tables = all(m._meta.db_table in tables for m in models)

        self._refuse_if_other_apps_depend(connection)

        if has_tables:
            self.stdout.write(f'This deletes from the database "{database}":')
            for model in models:
                count = model._base_manager.using(database).count()
                self.stdout.write(f"  {count:>6}  {model._meta.verbose_name_plural}")
            files = [] if keep_files else self._file_names(GeneratedDocument, database)
        else:
            self.stdout.write(f'The tables are not (all) in the database "{database}"; '
                              "removing what is left.")
            files = []
        if keep_files:
            self.stdout.write("The files of generated documents are kept.")
        elif has_tables:
            self.stdout.write(f"  {len(files):>6}  stored files of generated documents")
        self.stdout.write("It also removes the package's content types and permissions.")

        if interactive:
            answer = input("This cannot be undone. Type 'yes' to continue: ")
            if answer.strip().lower() != "yes":
                raise CommandError("Cancelled; nothing was changed.")

        deleted, failed = self._delete_files(files)
        # Before the tables go: deleting a content type updates rows that point to it.
        stale_types = not self._delete_content_types(database)
        call_command("migrate", APP_LABEL, "zero", database=database, interactive=False,
                     verbosity=max(verbosity - 1, 0), stdout=self.stdout)
        self._clear_cache()

        if files:
            self.stdout.write(f"Deleted {deleted} file(s).")
        for name, error in failed:
            self.stdout.write(self.style.WARNING(f"Could not delete {name}: {error}"))
        if stale_types:
            self.stdout.write(self.style.WARNING(
                "The content types could not be removed. After step 1 below, run "
                "`python manage.py remove_stale_contenttypes --include-stale-apps`."))
        self.stdout.write(self.style.SUCCESS("The package's data is removed."))
        self.stdout.write(
            "To finish:\n"
            '  1. Take "templates_pro" (and "templates_pro.samples") out of INSTALLED_APPS,\n'
            "     and remove the TEMPLATES_PRO setting, the templates_pro.urls include and\n"
            "     your doctemplate_types.py modules.\n"
            "  2. pip uninstall django-templates-pro\n"
            "Do not run `migrate` before step 1: it would create the tables again.")

    # -- steps ---------------------------------------------------------------

    def _refuse_if_other_apps_depend(self, connection):
        """`migrate zero` also unapplies migrations that depend on ours: never do that silently."""
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan([(APP_LABEL, None)])
        others = sorted({f"{m.app_label}.{m.name}" for m, _backwards in plan
                         if m.app_label != APP_LABEL})
        if others:
            raise CommandError(
                "Other apps have migrations that depend on templates_pro (a ForeignKey to one "
                "of its models, for example): " + ", ".join(others) + ". Dropping the tables "
                "would unapply them too. Remove those fields and migrate first.")

    @staticmethod
    def _file_names(model, database):
        names = model._base_manager.using(database).exclude(file="").values_list("file", flat=True)
        return sorted(set(names))

    @staticmethod
    def _delete_files(names):
        if not names:
            return 0, []
        from templates_pro.models import generated_storage

        storage = generated_storage()
        deleted, failed = 0, []
        for name in names:
            try:
                storage.delete(name)
                deleted += 1
            except Exception as exc:  # a storage problem must not stop the cleanup
                failed.append((name, exc))
        return deleted, failed

    @staticmethod
    def _delete_content_types(database) -> bool:
        """Permissions and admin log entries go with their content type (cascade)."""
        from django.contrib.contenttypes.models import ContentType
        from django.db import DatabaseError, transaction

        try:
            with transaction.atomic(using=database):
                ContentType.objects.using(database).filter(app_label=APP_LABEL).delete()
        except DatabaseError:  # the tables are already gone, so the cascade cannot run
            return False
        finally:
            ContentType.objects.clear_cache()
        return True

    @staticmethod
    def _clear_cache():
        from templates_pro import services

        try:
            for kind in services._VERSION_KEYS:
                services.bump_version(kind)
        except Exception:  # an unreachable cache is not a reason to fail here
            pass
