from typing import Any

from pydantic import BaseModel
from arango.exceptions import DocumentGetError
from arango_orm import Database, Collection

from .import_utils import import_module
from ..db.gde_models import CollectionConfig, UserGraph
from ..db.general_models import Node, Link
from ..schemas import NodeRequestSchema, GraphResponseSchema


class CollectionInfoModel(BaseModel):
    name: str
    is_edge: bool = False
    collection_schema: Any = None


class NodeManager:
    "Manage operations on node like post-processing after db-fetch etc"

    IGNORE_FIELDS = {"rev_", "_id", "label", "node_type", "user_graph"}
    FIELD_TRANSLATIONS = {"source": "_from", "target": "_to"}

    def __init__(self, db: Database) -> None:
        self.db: Database = db
        self._collection_map: dict[str, CollectionInfoModel] = {}
        self._vertex_collections = []
        self._edge_collections = []

    @property
    def collections_map(self) -> dict:
        if not self._collection_map:
            db_collections = self.db._db.collections()
            collections_configs: dict[str, CollectionConfig] = {
                cc.key_: cc for cc in self.db.query(CollectionConfig).all()
            }
            for db_col in db_collections:
                if db_col["system"] is True:
                    continue

                self._collection_map[db_col["name"]] = CollectionInfoModel(
                    name=db_col["name"], is_edge=db_col["type"] == "edge"
                )
                # See if the collection has a Collection config
                if db_col["name"] in collections_configs:
                    schema_fqmn = collections_configs[db_col["name"]].fields_schema
                    schema = import_module(schema_fqmn)
                    self._collection_map[db_col["name"]].collection_schema = schema

        return self._collection_map

    @property
    def vertex_collections(self) -> list[str]:
        if not self._vertex_collections:
            self._vertex_collections = [
                col for col in self.collections_map if not self.collections_map[col].is_edge
            ]

        return self._vertex_collections

    @property
    def edge_collections(self) -> list[str]:
        if not self._edge_collections:
            self._edge_collections = [
                col for col in self.collections_map if self.collections_map[col].is_edge
            ]

        return self._edge_collections

    def _make_item_dict(self, item: NodeRequestSchema) -> dict:
        item_dict = item.model_dump(by_alias=True, mode="json")
        item_dict["_key"] = item._key

        return item_dict

    def _post_process_item_dict(self, item_dict: dict) -> dict:
        "Do key translations and other post process operations before an item dict can be returned."
        for k, v in self.FIELD_TRANSLATIONS.items():
            if v in item_dict:
                item_dict[k] = item_dict.pop(v)

        return item_dict

    def make_item_object(self, item: NodeRequestSchema) -> Collection | None:
        # check if collection is a general collection (node or link)
        item_obj = None
        item_dict = self._make_item_dict(item)
        collection_name = item._collection

        # TODO: Later only do translations based on collection type. e.g, _to and _from should only be
        # done for edges.
        for k, v in self.FIELD_TRANSLATIONS.items():
            if k in item_dict:
                item_dict[v] = item_dict.pop(k)

        if collection_name == Node.__collection__:
            item_obj = Node(**item_dict)
        elif collection_name == Link.__collection__:
            item_obj = Link(**item_dict)
        elif collection_name in self.collections_map:
            # create object from schema
            if self.collections_map[collection_name].collection_schema:
                item_obj = self.collections_map[collection_name].collection_schema(**item_dict)

        return item_obj

    def _make_item_response(self, item: NodeRequestSchema) -> dict | None:
        item_obj = self.make_item_object(item)

        if item_obj:
            # if we have an item object then use it's model_dump to generate new
            # item dict (so validators and other processing on model class is applied.)
            item_dict = item_obj.model_dump(mode="json", by_alias=True)
            item_dict["_id"] = item_obj.id_
        else:
            item_dict = self._make_item_dict(item)

        return self._post_process_item_dict(item_dict)

    def get_item(self, item_id: str) -> dict | None:
        try:
            item_dict = self.db._db.document(item_id)
            if item_dict is None:
                return None

        except DocumentGetError:
            return None

        item_obj = NodeRequestSchema(**item_dict)

        return self._make_item_response(item_obj)

    def get_item_from_db_obj(self, item: Collection) -> dict | None:
        item_obj = NodeRequestSchema(_id=item.id_, **item.model_dump(mode="json", by_alias=True))

        return self._make_item_response(item_obj)

    def add_item(self, item: NodeRequestSchema) -> dict:
        # check if collection is a general collection (node or link)
        item_obj = self.make_item_object(item)

        if item_obj is None:
            collection_name, item_key = item.id_.split("/", 2)
            # Just insert the document without going through orm validation
            item_dict = self._make_item_dict(item)
            doc: dict = self.db._db.insert_document(item._collection, item_dict)

            item_dict.update(doc)
            item_dict["_id"] = doc["_id"]

            return self._post_process_item_dict(item_dict)

        else:
            self.db.add(item_obj)
            item_dict = item_obj.model_dump(by_alias=True, mode="json")
            item_dict["_id"] = item_obj.id_

            return self._post_process_item_dict(item_dict)

    def update_item(self, item: NodeRequestSchema) -> dict:
        # check if collection is a general collection (node or link)
        item_obj = self.make_item_object(item)

        if item_obj is None:
            item_dict = self._make_item_dict(item)
            doc: dict = self.db._db.replace_document(item_dict, return_new=True)

            item_dict.update(doc)
            item_dict["_id"] = doc["_id"]

            return self._post_process_item_dict(item_dict)

        else:
            self.db.update(item_obj, merge=False)
            item_dict = item_obj.model_dump(by_alias=True, mode="json")
            item_dict["_id"] = item_obj.id_

            return self._post_process_item_dict(item_dict)

    def delete_item(self, item: str | NodeRequestSchema) -> None:
        if isinstance(item, str):
            item = NodeRequestSchema(_id=item)

        item_obj = self.make_item_object(item)

        if item_obj is None:
            self.db._db.delete_document(item.id_)
        else:
            # If item's collection has schema, use collection's delete to trigger events etc.
            self.db.delete(item_obj)

        # Delete any linked edges if item is a vertex
        if item._collection in self.vertex_collections:
            # TODO: Once arango-orm has anonymous graph traversals, use that to get edges if more performant
            for edge_collection in self.edge_collections:
                aql = "FOR rec IN @@collection FILTER rec._from == @from OR rec._to == @to REMOVE rec IN @@collection"
                self.db.aql.execute(
                    aql,
                    bind_vars={"@collection": edge_collection, "from": item.id_, "to": item.id_},
                )

    def load_user_graph(self, graph_key: str) -> GraphResponseSchema:
        ug: UserGraph = self.db.query(UserGraph).by_key(graph_key)
        ret = GraphResponseSchema(graph_name=ug.name, layouts=ug.layout, nodes={}, edges={})

        vertices_by_collection: dict[str : list[str]] = {}
        edges_by_collection: dict[str : list[str]] = {}

        for v_id in ug.nodes:
            collection_name = v_id.split("/", 2)[0]
            if collection_name not in vertices_by_collection:
                vertices_by_collection[collection_name] = []

            vertices_by_collection[collection_name].append(v_id)

        for e_id in ug.edges:
            collection_name = e_id.split("/", 2)[0]
            if collection_name not in edges_by_collection:
                edges_by_collection[collection_name] = []

            edges_by_collection[collection_name].append(e_id)

        for collection_name, ids in vertices_by_collection.items():
            if (
                collection_name not in self.collections_map
                or self.collections_map[collection_name].is_edge
            ):
                continue

            CollectionClass = self.collections_map[collection_name].collection_schema
            recs = self.db.query(CollectionClass).by_keys(ids)
            for rec in recs:
                ret.nodes[rec._id] = self.get_item_from_db_obj(rec)

        for collection_name, ids in edges_by_collection.items():
            if (
                collection_name not in self.collections_map
                or not self.collections_map[collection_name].is_edge
            ):
                continue

            CollectionClass = self.collections_map[collection_name].collection_schema
            link_recs = self.db.query(CollectionClass).by_keys(ids)
            for l_rec in link_recs:
                ret.edges[l_rec._id] = self.get_item_from_db_obj(l_rec)

        return ret
