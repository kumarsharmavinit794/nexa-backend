import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.core.config import BASE_DIR


POSTMAN_COLLECTION_NAME = "Nexa Recruitment API"
POSTMAN_COLLECTION_PATH = BASE_DIR / "docs" / "postman_collection.json"
ALLOWED_METHODS = {"get", "post", "put", "delete", "patch"}


def generate_postman_collection(app: FastAPI) -> dict[str, Any]:
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    components = openapi_schema.get("components", {})
    grouped_items: dict[str, list[dict[str, Any]]] = {}

    for path, path_item in sorted(openapi_schema.get("paths", {}).items()):
        for method, operation in sorted(path_item.items()):
            if method not in ALLOWED_METHODS:
                continue

            tag = (operation.get("tags") or ["misc"])[0].title()
            grouped_items.setdefault(tag, []).append(
                _build_collection_item(
                    path=path,
                    method=method.upper(),
                    operation=operation,
                    openapi_schema=openapi_schema,
                    components=components,
                )
            )

    return {
        "info": {
            "_postman_id": "nexa-recruitment-api",
            "name": POSTMAN_COLLECTION_NAME,
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "description": "Generated automatically from the FastAPI OpenAPI schema.",
        },
        "variable": [
            {"key": "baseUrl", "value": "http://127.0.0.1:8000"},
            {"key": "accessToken", "value": ""},
            {"key": "refreshToken", "value": ""},
        ],
        "item": [
            {"name": group_name, "item": items}
            for group_name, items in grouped_items.items()
        ],
    }


def save_postman_collection(app: FastAPI) -> Path:
    collection = generate_postman_collection(app)
    POSTMAN_COLLECTION_PATH.parent.mkdir(parents=True, exist_ok=True)
    POSTMAN_COLLECTION_PATH.write_text(
        json.dumps(collection, indent=2),
        encoding="utf-8",
    )
    return POSTMAN_COLLECTION_PATH


def generate_and_save_postman_collection(app: FastAPI) -> dict[str, Any]:
    collection = generate_postman_collection(app)
    POSTMAN_COLLECTION_PATH.parent.mkdir(parents=True, exist_ok=True)
    POSTMAN_COLLECTION_PATH.write_text(
        json.dumps(collection, indent=2),
        encoding="utf-8",
    )
    return collection


def _build_collection_item(
    path: str,
    method: str,
    operation: dict[str, Any],
    openapi_schema: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    request: dict[str, Any] = {
        "method": method,
        "header": _build_headers(operation, components),
        "url": _build_url(path, operation, components),
        "description": operation.get("description") or operation.get("summary") or "",
    }

    auth = _build_auth(operation, openapi_schema)
    if auth is not None:
        request["auth"] = auth

    body = _build_body(operation, components)
    if body is not None:
        request["body"] = body

    return {
        "name": operation.get("summary") or f"{method} {path}",
        "request": request,
        "response": [],
    }


def _build_auth(operation: dict[str, Any], openapi_schema: dict[str, Any]) -> dict[str, Any] | None:
    security = operation.get("security", openapi_schema.get("security", []))
    if not security:
        return None

    security_schemes = openapi_schema.get("components", {}).get("securitySchemes", {})
    for requirement in security:
        for scheme_name in requirement:
            scheme = security_schemes.get(scheme_name, {})
            scheme_type = scheme.get("type")
            if scheme_type in {"http", "oauth2"}:
                return {
                    "type": "bearer",
                    "bearer": [{"key": "token", "value": "{{accessToken}}", "type": "string"}],
                }
            if scheme_type == "apiKey" and scheme.get("in") == "header":
                header_name = scheme.get("name", "X-API-Key")
                return {
                    "type": "apikey",
                    "apikey": [
                        {"key": "key", "value": header_name, "type": "string"},
                        {"key": "value", "value": "{{apiKey}}", "type": "string"},
                        {"key": "in", "value": "header", "type": "string"},
                    ],
                }

    return None


def _build_headers(operation: dict[str, Any], components: dict[str, Any]) -> list[dict[str, Any]]:
    headers: list[dict[str, Any]] = []
    for parameter in operation.get("parameters", []):
        resolved_parameter = _resolve_schema(parameter, components)
        if resolved_parameter.get("in") != "header":
            continue
        headers.append(
            {
                "key": resolved_parameter["name"],
                "value": _stringify_example(
                    _schema_to_example(resolved_parameter.get("schema"), components)
                ),
                "type": "text",
                "description": resolved_parameter.get("description", ""),
            }
        )

    content_types = list((operation.get("requestBody") or {}).get("content", {}).keys())
    if content_types:
        headers.append(
            {
                "key": "Content-Type",
                "value": content_types[0],
                "type": "text",
            }
        )

    return headers


def _build_url(path: str, operation: dict[str, Any], components: dict[str, Any]) -> dict[str, Any]:
    parameters = [
        _resolve_schema(parameter, components)
        for parameter in operation.get("parameters", [])
    ]
    path_variables: list[dict[str, Any]] = []
    query_params: list[dict[str, Any]] = []
    path_segments: list[str] = []

    parameter_by_name = {parameter["name"]: parameter for parameter in parameters}
    for segment in path.strip("/").split("/"):
        if segment.startswith("{") and segment.endswith("}"):
            name = segment[1:-1]
            parameter = parameter_by_name.get(name, {})
            path_segments.append(f":{name}")
            path_variables.append(
                {
                    "key": name,
                    "value": _stringify_example(
                        _schema_to_example(parameter.get("schema"), components)
                    ),
                    "description": parameter.get("description", ""),
                }
            )
        elif segment:
            path_segments.append(segment)

    for parameter in parameters:
        if parameter.get("in") != "query":
            continue
        query_params.append(
            {
                "key": parameter["name"],
                "value": _stringify_example(
                    _schema_to_example(parameter.get("schema"), components)
                ),
                "description": parameter.get("description", ""),
                "disabled": not parameter.get("required", False),
            }
        )

    raw_path = "/" + "/".join(path_segments) if path_segments else ""
    url: dict[str, Any] = {
        "raw": f"{{{{baseUrl}}}}{raw_path}",
        "host": ["{{baseUrl}}"],
        "path": path_segments,
    }
    if query_params:
        url["query"] = query_params
    if path_variables:
        url["variable"] = path_variables

    return url


def _build_body(operation: dict[str, Any], components: dict[str, Any]) -> dict[str, Any] | None:
    request_body = operation.get("requestBody")
    if not request_body:
        return None

    request_body = _resolve_schema(request_body, components)
    content = request_body.get("content", {})
    if not content:
        return None

    content_type, media_type = next(iter(content.items()))
    schema = media_type.get("schema", {})

    if content_type == "application/json":
        example = _schema_to_example(schema, components)
        return {
            "mode": "raw",
            "raw": json.dumps(example, indent=2),
            "options": {"raw": {"language": "json"}},
        }

    if content_type == "application/x-www-form-urlencoded":
        return {
            "mode": "urlencoded",
            "urlencoded": _schema_to_form_entries(schema, components, mode="text"),
        }

    if content_type == "multipart/form-data":
        return {
            "mode": "formdata",
            "formdata": _schema_to_form_entries(schema, components, mode="formdata"),
        }

    return {
        "mode": "raw",
        "raw": json.dumps(_schema_to_example(schema, components), indent=2),
    }


def _schema_to_form_entries(
    schema: dict[str, Any],
    components: dict[str, Any],
    mode: str,
) -> list[dict[str, Any]]:
    resolved_schema = _resolve_schema(schema, components)
    properties = resolved_schema.get("properties", {})
    required = set(resolved_schema.get("required", []))
    entries: list[dict[str, Any]] = []

    for name, property_schema in properties.items():
        resolved_property = _resolve_schema(property_schema, components)
        property_type = "file" if _is_file_schema(resolved_property) else "text"
        value = "" if property_type == "file" else _stringify_example(
            _schema_to_example(resolved_property, components)
        )
        entry = {
            "key": name,
            "value": value,
            "type": property_type if mode == "formdata" else "text",
            "description": resolved_property.get("description", ""),
            "disabled": name not in required,
        }
        entries.append(entry)

    return entries


def _schema_to_example(
    schema: dict[str, Any] | None,
    components: dict[str, Any],
    seen: set[str] | None = None,
) -> Any:
    if not schema:
        return ""

    resolved_schema = _resolve_schema(schema, components, seen=seen)

    if "example" in resolved_schema:
        return resolved_schema["example"]
    if "default" in resolved_schema:
        return resolved_schema["default"]
    if resolved_schema.get("enum"):
        return resolved_schema["enum"][0]
    if "const" in resolved_schema:
        return resolved_schema["const"]
    if "anyOf" in resolved_schema:
        return _schema_to_example(resolved_schema["anyOf"][0], components, seen=seen)
    if "oneOf" in resolved_schema:
        return _schema_to_example(resolved_schema["oneOf"][0], components, seen=seen)
    if "allOf" in resolved_schema:
        merged: dict[str, Any] = {"type": "object", "properties": {}, "required": []}
        for part in resolved_schema["allOf"]:
            resolved_part = _resolve_schema(part, components, seen=seen)
            merged["properties"].update(resolved_part.get("properties", {}))
            merged["required"].extend(resolved_part.get("required", []))
        return _schema_to_example(merged, components, seen=seen)

    schema_type = resolved_schema.get("type")
    if schema_type == "object" or "properties" in resolved_schema:
        properties = resolved_schema.get("properties", {})
        return {
            key: _schema_to_example(value, components, seen=seen)
            for key, value in properties.items()
        }
    if schema_type == "array":
        return [_schema_to_example(resolved_schema.get("items", {}), components, seen=seen)]
    if schema_type == "integer":
        return 1
    if schema_type == "number":
        return 1.0
    if schema_type == "boolean":
        return True

    schema_format = resolved_schema.get("format")
    if schema_format == "email":
        return "user@example.com"
    if schema_format == "password":
        return "password123"
    if schema_format == "binary":
        return ""
    if schema_format == "date-time":
        return "2026-01-01T00:00:00Z"

    return "string"


def _resolve_schema(
    schema: dict[str, Any],
    components: dict[str, Any],
    seen: set[str] | None = None,
) -> dict[str, Any]:
    if "$ref" not in schema:
        return schema

    reference = schema["$ref"].split("/")[-1]
    current_seen = seen or set()
    if reference in current_seen:
        return {}

    next_schema = components.get("schemas", {}).get(reference, {})
    return _resolve_schema(next_schema, components, seen=current_seen | {reference})


def _is_file_schema(schema: dict[str, Any]) -> bool:
    if schema.get("format") == "binary":
        return True
    if schema.get("contentMediaType"):
        return True
    for key in ("anyOf", "oneOf", "allOf"):
        for item in schema.get(key, []):
            if _is_file_schema(item):
                return True
    return False


def _stringify_example(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    if value is None:
        return ""
    return str(value)
