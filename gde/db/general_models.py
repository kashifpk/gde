import logging

from pydantic import Field, ConfigDict
from arango_orm import Collection, Relation, Graph, GraphConnection


log = logging.getLogger(__name__)


class Node(Collection):
    "Nodes for general purpose graph data storage"

    __collection__ = "nodes"

    model_config = ConfigDict(extra="allow")

    key_: str = Field(..., alias="_key")  # user supplied key
    node_type: str | None = None


class Link(Relation):
    "Linkages to nodes for generaal purpose graphs"

    __collection__ = "links"

    model_config = ConfigDict(extra="allow")

    node_type: str | None = None


class GeneralGraph(Graph):
    __graph__ = "general_graph"

    graph_connections = [GraphConnection(Node, Link, Node)]
