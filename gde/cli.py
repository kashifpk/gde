import typer

from .commands import db as cmd_db
from .app_init import app_init

app = typer.Typer()
app.add_typer(cmd_db.app, name="db", help="Manage the database")


@app.callback()
def cli_init(ctx: typer.Context):
    """
    Initialize the application.
    """
    app_init()


def main():
    app()
