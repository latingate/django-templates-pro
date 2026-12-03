import os
from io import StringIO

import pytest
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

from templates_pro import services
from templates_pro.management.commands import templates_pro_uninstall as command
from templates_pro.models import DocumentTemplate, SiteConstant

# Dropping tables on SQLite cannot run inside the transaction of a normal test.
pytestmark = pytest.mark.django_db(transaction=True)

TABLES = {
    "templates_pro_siteconstant", "templates_pro_templateblock",
    "templates_pro_documenttemplate", "templates_pro_generateddocument",
}


@pytest.fixture(autouse=True)
def _restore_tables():
    yield
    call_command("migrate", "templates_pro", verbosity=0)


@pytest.fixture
def stored(settings, tmp_path):
    """One constant, one template and one generated document with its file."""
    settings.MEDIA_ROOT = str(tmp_path)
    SiteConstant.objects.create(key="company_name", value="Acme")
    tpl = DocumentTemplate.objects.create(
        name="Letter", slug="letter", template_type="letter", body="<p>Hello</p>",
        output_formats=["txt"])
    record = services.generate(tpl, {"recipient": {"name": "Dana"}}, fmt="txt")
    return record.file.path


def run(*args):
    out = StringIO()
    call_command("templates_pro_uninstall", *args, stdout=out)
    return out.getvalue()


def existing_tables():
    return TABLES & set(connection.introspection.table_names())


def test_removes_tables_files_content_types_and_migration_rows(stored):
    assert os.path.exists(stored)
    assert ContentType.objects.filter(app_label="templates_pro").exists()

    out = run("--noinput")

    assert "Deleted 1 file(s)." in out
    assert not os.path.exists(stored)
    assert existing_tables() == set()
    assert not ContentType.objects.filter(app_label="templates_pro").exists()
    assert not Permission.objects.filter(content_type__app_label="templates_pro").exists()
    assert not MigrationRecorder.Migration.objects.filter(app="templates_pro").exists()
    # Other apps are untouched.
    assert ContentType.objects.filter(app_label="auth").exists()


def test_keep_files(stored):
    out = run("--noinput", "--keep-files")
    assert "kept" in out
    assert os.path.exists(stored)
    assert existing_tables() == set()


def test_asks_and_cancels(stored, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _prompt="": "no")
    with pytest.raises(CommandError, match="nothing was changed"):
        run()
    assert existing_tables() == TABLES
    assert os.path.exists(stored)
    assert SiteConstant.objects.count() == 1

    monkeypatch.setattr("builtins.input", lambda _prompt="": "yes")
    run()
    assert existing_tables() == set()


def test_running_twice_is_harmless():
    run("--noinput")
    out = run("--noinput")
    assert "removing what is left" in out
    assert existing_tables() == set()


def test_refuses_when_other_apps_depend_on_the_package(stored, monkeypatch):
    class FakeMigration:
        def __init__(self, app_label, name):
            self.app_label, self.name = app_label, name

    plan = [(FakeMigration("billing", "0007_invoice_template"), True),
            (FakeMigration("templates_pro", "0001_initial"), True)]
    with monkeypatch.context() as patch:  # undone before the fixture migrates again
        patch.setattr(command.MigrationExecutor, "migration_plan", lambda self, targets: plan)
        with pytest.raises(CommandError, match="billing.0007_invoice_template"):
            run("--noinput")
    assert existing_tables() == TABLES
