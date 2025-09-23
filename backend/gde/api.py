import logging

from fastapi import Depends, Request, HTTPException, status, Response
from fastapi_views import ViewRouter
from arango_orm import Database

from . import API_BASE

from .utils.cbv import cbv
from .utils.inferring_router import InferringRouter
from .utils.crud import CRUDAPIBase
from .utils.node_manager import NodeManager
from .db import get_db
from .db.gde_models import UserGraph, NodeType, CollectionConfig

from .schemas import NodeResponseSchema, NodeRequestSchema, GraphRequestSchema, GraphResponseSchema

log = logging.getLogger(__name__)

router = InferringRouter()
# API_PATH = API_BASE + "user-graphs"


@cbv(router)
class UserGraphAPI:
    """Class based API for managing user graphs."""

    request: Request

    db: Database = Depends(get_db)
    USER_GRAPH_API_PATH = API_BASE + "user-graphs"

    @router.get(USER_GRAPH_API_PATH)
    def list_user_graphs(self) -> list[dict]:
        "List available user graphs"
        aql = 'FOR ug IN ' + UserGraph.__collection__ + ' RETURN {"key_": ug._key, "name": ug.name}'
        res = self.db._db.aql.execute(aql)

        return res

    @router.get(USER_GRAPH_API_PATH + "/{graph_key}")
    def get_user_graph(self, graph_key: str) -> GraphResponseSchema:


        node_manager = NodeManager(self.db)
        ret: GraphResponseSchema = node_manager.load_user_graph(graph_key)

        return ret

    @router.post(USER_GRAPH_API_PATH)
    def save_graph(self, item: GraphRequestSchema) -> str:
        log.debug(item)
        is_new_graph = True

        ug: UserGraph | None = self.db.query(UserGraph).filter_by(_key=item.graph_key).first()
        # if ug is not None:
        #     raise HTTPException(status_code=status.HTTP_406_NOT_ACCEPTABLE, detail="Already exists")

        if ug:
            is_new_graph = False
        else:
            ug = UserGraph(_key=item.graph_key, name=item.graph_name)

        ug.layout = item.layout
        ug.edges = item.edges
        ug.nodes = list(item.layout.get('nodes', {}).keys())

        if is_new_graph:
            self.db.add(ug)
            ret_msg = f"Graph '{ug._key}' created"
        else:
            self.db.update(ug)
            ret_msg = f"Graph '{ug._key}' updated"
        # for n_key, node in item.nodes.items():
        #     node["_key"] = n_key
        #     new_node = Node(user_graph=ug._key, **node)
        #     self.db.add(new_node)
        #     log.debug(f"New node: {new_node}")

        # for e_key, edge in item.edges.items():
        #     e_from = Node.__collection__ + "/" + edge["source"]
        #     e_to = Node.__collection__ + "/" + edge["target"]

        #     del edge["source"]
        #     del edge["target"]

        #     if "_key" in edge:
        #         del edge["_key"]

        #     new_link = Link(_key=e_key, _from=e_from, _to=e_to, user_graph=ug._key, **edge)
        #     self.db.add(new_link)
        #     log.debug(f"New link: {new_link}")

        return ret_msg


@cbv(router)
class InfoAPI:
    "Database information API"

    request: Request
    db: Database = Depends(get_db)
    BASE_PATH = API_BASE + "info"

    @router.get(BASE_PATH + "/collections")
    def get_collections(self) -> list[str]:
        node_manager = NodeManager(self.db)
        return node_manager.collections_map.keys()

    @router.get(BASE_PATH + "/vertices")
    def get_vertices(self) -> list[str]:
        node_manager = NodeManager(self.db)
        return node_manager.vertex_collections

    @router.get(BASE_PATH + "/edges")
    def get_edges(self) -> list[str]:
        node_manager = NodeManager(self.db)
        return node_manager.edge_collections


@cbv(router)
class ItemsAPI:
    """Class based API for managing and querying items (nodes/edges)."""

    request: Request

    db: Database = Depends(get_db)

    ITEMS_API_PATH = API_BASE + "items"

    @router.get(ITEMS_API_PATH + "/{collection}/{item_key}")
    def get_item(self, collection: str, item_key: str) -> NodeResponseSchema:
        node_manager = NodeManager(self.db)
        item_dict = node_manager.get_item(collection + '/' + item_key)
        if item_dict is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")

        return NodeResponseSchema(**item_dict)

    @router.post(ITEMS_API_PATH, status_code=status.HTTP_201_CREATED)
    def add_item(self, item: NodeRequestSchema) -> NodeResponseSchema:
        node_manager = NodeManager(self.db)
        item_dict = node_manager.add_item(item)
        return NodeResponseSchema(**item_dict)

    @router.put(ITEMS_API_PATH)
    def update_item(self, item: NodeRequestSchema) -> NodeResponseSchema:
        node_manager = NodeManager(self.db)
        item_dict = node_manager.update_item(item)
        return NodeResponseSchema(**item_dict)

    @router.delete(ITEMS_API_PATH + "/{collection}/{item_key}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item(self, collection: str, item_key: str):
        node_manager = NodeManager(self.db)
        node_manager.delete_item(collection + '/' + item_key)

        return Response(status_code=status.HTTP_204_NO_CONTENT)




class CollectionsConfigAPI(CRUDAPIBase):
    response_schema = CollectionConfig
    MODEL = CollectionConfig
    log = logging.getLogger("CollectionsConfigAPI")


collections_config_api_router = ViewRouter(prefix="/collections-config")
collections_config_api_router.register_view(CollectionsConfigAPI)


class NodeTypesAPI(CRUDAPIBase):
    response_schema = NodeType
    MODEL = NodeType
    log = logging.getLogger("NodeTypesAPI")


node_type_api_router = ViewRouter(prefix="/node-types")
node_type_api_router.register_view(NodeTypesAPI)
