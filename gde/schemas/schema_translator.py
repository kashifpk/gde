from typing import Literal, Type

from pydantic import BaseModel
from arango_orm import Database, Collection

from ..db.models import Link, Node
from .we import GraphInfo, Task, Transition, TaskGraphInstance, ExecutionStart, Execution, Next


class SchemaTranslator:
    """
    Schema Translator

    Translate between db models (usually Node or Link objects) and use case specific schema
    like GraphInfo, Task etc. This helps in using only 2 collections (Node and Link) in the
    DB for all types of linked graphs and interpreting them using their schema at code level.
    """

    supported_schemas = [
        GraphInfo,
        Task,
        Transition,
        TaskGraphInstance,
        ExecutionStart,
        Execution,
        Next,
    ]

    none_fields_to_clean = ('_key', '_rev')

    def __init__(self) -> None:
        self._build_schema_map()

    def _build_schema_map(self):
        self.schema_map = {}
        for SchemaClass in self.supported_schemas:
            if hasattr(SchemaClass, '_node_type'):
                self.schema_map[SchemaClass._node_type.default] = SchemaClass

    def model_to_schema(
        self, model_obj: Collection, schema_cls: Type[BaseModel] | None = None
    ) -> BaseModel:
        if schema_cls is None:
            if hasattr(model_obj, "meta_") and model_obj.meta_ and model_obj.meta_.node_type:
                node_type = model_obj.meta_.node_type
                schema_cls = self.schema_map.get(node_type, None)

        if schema_cls is None:
            raise KeyError("Schema not found for the model")

        schema_obj = schema_cls(**model_obj.model_dump(by_alias=True))

        return schema_obj

    def schema_to_model(
        self, schema_obj: BaseModel, model_cls: Type[Collection] | None = None
    ) -> Collection:

        if model_cls is None:
            if schema_obj.__class__._node_type.default not in self.schema_map:
                raise KeyError("Model not found for the schema")

            if hasattr(schema_obj, 'from_'):
                model_cls = Link
            else:
                model_cls = Node

        data = schema_obj.model_dump(by_alias=True)
        for k in self.none_fields_to_clean:
            if k in data and data.get(k, None) is None:
                del data[k]

        if data.get('_meta', None) is None:
            data['_meta'] = {}

        data['_meta']['node_type'] = schema_obj.__class__._node_type.default
        model_obj = model_cls(**data)

        return model_obj
