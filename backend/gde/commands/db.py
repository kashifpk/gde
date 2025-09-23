"Database management commands."

import typer
from rich import print

from ..db import get_db
from ..db.gde_models import Setting, UserGraph, NodeType, CollectionConfig
from ..db.general_models import GeneralGraph
app = typer.Typer()


@app.command()
def init():
    "Initialize database (create tables etc)"
    db = get_db()
    db.create_all([Setting, UserGraph, NodeType, CollectionConfig, GeneralGraph])
    print("[green]Database initialization done.[/green]")
