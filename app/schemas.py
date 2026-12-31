from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    """Base for request and response bodies: camelCase in JSON, snake_case in Python."""

    model_config = ConfigDict(alias_generator=to_camel)


class ApiResponse(ApiModel):
    """Base for responses, which our own code creates with the Python field names."""

    model_config = ConfigDict(validate_by_name=True, validate_by_alias=True)
