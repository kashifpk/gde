import logging
from typing import Any

from pydantic import Field, ConfigDict, BaseModel
from arango_orm import Collection

from . import get_db

from ..utils.import_utils import import_module
from ..utils.json_schema_generator import TolerantGenerateJsonSchema


log = logging.getLogger(__name__)


class Setting(Collection):
    __collection__ = "gde_settings"

    key_: str = Field(..., alias="_key")
    value: Any

    @classmethod
    def get(cls, key, default=None, db=None):
        if db is None:
            db = get_db()

        r = db.query(cls).filter_by(_key=key).first()
        if r is None:
            return default

        return r.value


class FieldSpecification(BaseModel):
    name: str
    label: str | None = None
    data_type: str
    content_type: str | None = None  # mime type style
    required: bool | None = None
    choices: list | None = None  # Possible acceptable values for the field


class ConfigCommonFields(BaseModel):
    label_field: str | None = None
    default_display_type: str | None = None
    default_display_value: str | None = None
    is_edge: bool = False
    allow_extra_fields: bool = True


class CollectionConfig(Collection, ConfigCommonFields):
    """
    Collection configuration.

    - label: Display label, if not present then key_ is used
    - display: Node/edge display style. Format is 'type:value'.
      Type can be color, icon or image. Example 'color:#ff00ff', 'icon:fas fa-circle'
    - is_edge: Whether this data is for a node or an edge.

    """

    __collection__ = "gde_collections_config"

    model_config = ConfigDict(extra="allow")

    key_: str = Field(..., alias="_key")  # Collection name
    fields_schema: str | None = None  # example we.GraphInfo (would import gde.schemas.we.GraphInfo)

    def model_dump(
        self,
        *,
        mode: str = "python",
        include: set[int] | set[str] | dict[int, Any] | dict[str, Any] | None = None,
        exclude: set[int] | set[str] | dict[int, Any] | dict[str, Any] | None = None,
        by_alias: bool = False,
        exclude_unset: bool = False,
        exclude_defaults: bool = False,
        exclude_none: bool = False,
        round_trip: bool = False,
        warnings: bool = True,
    ) -> dict[str, Any]:
        if self.fields_schema:
            schema = import_module(self.fields_schema)
            json_schema = schema.model_json_schema(
                by_alias=True, mode="serialization", schema_generator=TolerantGenerateJsonSchema
            )
            fields_to_ignore = ["_meta", "_key", "_rev", "_from", "_to", "user_graph"]
            self.fields = []

            for fname, finfo in json_schema["properties"].items():
                if fname in fields_to_ignore:
                    continue

                is_field_required = fname in json_schema.get("required", [])
                ftype = None

                if "type" in finfo:
                    ftype = finfo["type"]
                elif "oneOf" in finfo:
                    for x in finfo["oneOf"]:
                        if "type" in x:
                            ftype = x["type"]
                            break

                elif "anyOf" in finfo:
                    for x in finfo["anyOf"]:
                        if "type" in x:
                            ftype = x["type"]
                            break

                if ftype is None:  # skip special fields in json schema like $ref
                    continue
                choices = None
                if hasattr(schema, "_schema_extra"):
                    choices = schema._schema_extra.default.get(fname, {}).get("choices")

                self.fields.append(
                    FieldSpecification(
                        name=fname, data_type=ftype, required=is_field_required, choices=choices
                    )
                )

        return super().model_dump(
            mode=mode,
            include=include,
            exclude=exclude,
            by_alias=by_alias,
            exclude_unset=exclude_unset,
            exclude_defaults=exclude_defaults,
            exclude_none=exclude_none,
            round_trip=round_trip,
            warnings=warnings,
        )


class NodeType(Collection, ConfigCommonFields):
    """
    Node types configuration.

    - label: Display label, if not present then key_ is used
    - display: Node/edge display style. Format is 'type:value'.
      Type can be color, icon or image. Example 'color:#ff00ff', 'icon:fas fa-circle'
    - is_edge: Whether this data is for a node or an edge.

    """

    __collection__ = "gde_node_types"

    model_config = ConfigDict(extra="allow")

    key_: str = Field(..., alias="_key")  # Node type name/key

    fields: list[FieldSpecification] | None = None


class UserGraph(Collection):
    "Information about graphs created by user"

    __collection__ = "gde_user_graphs"

    model_config = ConfigDict(extra="allow")

    key_: str = Field(..., alias="_key")  # graph name
    name: str | None = None  # Graph's dispaly title, uses key if None
    start_node: str | None = None
    layouts: dict | None = None


class Layout(Collection):
    "Graph display information related to set of nodes."

    __collection__ = "gde_layouts"

    model_config = ConfigDict(extra="allow")

    key_: str = Field(..., alias="_key")  # Layout name
    name: str | None = None  # Layout's dispaly title, uses key if None
    nodes: list[str] | None = None
    layouts: dict | None = None
