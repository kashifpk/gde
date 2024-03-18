import typer

from .commands import db as cmd_db
from .task_runner.task_runner import TaskRunner
from .db import get_db

from .app_init import app_init

app = typer.Typer()
app.add_typer(cmd_db.app, name="db", help="Manage the database")


@app.command()
def task_runner():
    "Run task runner"

    app_init()

    db = get_db()
    tr = TaskRunner(db)
    tr.connect()
    tr.start()


def main():
    app()
