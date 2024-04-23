from typing import Any

from pydantic_core import PydanticOmit, core_schema, to_jsonable_python, PydanticSerializationError
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaValue


class TolerantGenerateJsonSchema(GenerateJsonSchema):
    def encode_default(self, dft: Any) -> Any:
        """Encode a default value to a JSON-serializable value.

        This is used to encode default values for fields in the generated JSON schema.

        Args:
            dft: The default value to encode.

        Returns:
            The encoded default value.
        """
        config = self._config
        try:
            return to_jsonable_python(
                dft,
                timedelta_mode=config.ser_json_timedelta,
                bytes_mode=config.ser_json_bytes,
            )
        except PydanticSerializationError:
            raise PydanticOmit