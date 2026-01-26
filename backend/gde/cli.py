import typer

from .app_init import app_init

app = typer.Typer()


@app.callback()
def cli_init(ctx: typer.Context):
    """
    Initialize the application.
    """
    app_init()


@app.command()
def info():
    """Show application info."""
    from rich import print
    print("[bold]Graph Data Explorer (GDE) 2.0[/bold]")
    print("A file-based graph data explorer with database adapters.")


def main():
    app()
