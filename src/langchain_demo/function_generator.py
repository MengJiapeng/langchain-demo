import hashlib
import json
from typing import Any


def batch_generate_pydantic_functions_google_docstring(
    functions: dict[str, dict[str, Any]],
) -> tuple[str, str, str]:
    """
    批量生成带 Google 风格 docstring 的函数 + 共享 Pydantic 模型。

    ✅ 无副作用 | ✅ 自动去重 | ✅ 支持嵌套 object/array | ✅ AI 友好格式
    """
    model_cache: dict[str, tuple[str, str]] = {}
    used_names: set[str] = set()
    imports_needed: set[str] = {"BaseModel"}

    # --- 内部工具函数（同前，略作精简）---
    def _normalize_schema(schema: dict[str, Any]) -> dict[str, Any]:
        norm = {"properties": {}, "required": sorted(schema.get("required", []))}
        props = schema.get("properties", {})
        for k in sorted(props.keys()):
            prop = props[k]
            norm_prop = {"type": prop.get("type")}
            if prop.get("type") == "array":
                items = prop.get("items")
                if isinstance(items, dict) and items.get("type") == "object":
                    norm_prop["items"] = _normalize_schema(items)
                else:
                    norm_prop["items"] = items
            norm["properties"][k] = norm_prop
        return norm

    def _hash_schema(schema: dict[str, Any]) -> str:
        norm = _normalize_schema(schema)
        serialized = json.dumps(norm, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(serialized.encode()).hexdigest()[:12]

    def _camel_to_pascal(s: str) -> str:
        return "".join(
            word.capitalize() for word in s.replace("_", " ").replace("-", " ").split()
        )

    def _ensure_unique_name(base_name: str) -> str:
        if base_name not in used_names:
            used_names.add(base_name)
            return base_name
        counter = 1
        while f"{base_name}{counter}" in used_names:
            counter += 1
        unique_name = f"{base_name}{counter}"
        used_names.add(unique_name)
        return unique_name

    def _repr_default(val: Any) -> str:
        if isinstance(val, str):
            return f'"{val}"'
        elif val is None:
            return "None"
        elif isinstance(val, bool):
            return str(val)
        else:
            return str(val)

    def _get_field_type(field_info: dict[str, Any], field_name: str) -> str:
        field_type = field_info.get("type")
        if field_type == "object":
            schema_hash = _hash_schema(field_info)
            if schema_hash in model_cache:
                return model_cache[schema_hash][0]
            suggested_name = _camel_to_pascal(field_name)
            model_name = _ensure_unique_name(suggested_name)
            _generate_model_class(field_info, model_name, schema_hash)
            return model_name
        elif field_type == "array":
            items = field_info.get("items", {})
            if isinstance(items, dict):
                if items.get("type") == "object":
                    item_hash = _hash_schema(items)
                    if item_hash in model_cache:
                        item_model = model_cache[item_hash][0]
                    else:
                        item_name = _ensure_unique_name(
                            _camel_to_pascal(field_name + "_Item")
                        )
                        _generate_model_class(items, item_name, item_hash)
                        item_model = item_name
                    imports_needed.add("List")
                    return f"List[{item_model}]"
                else:
                    item_py_type = {
                        "string": "str",
                        "integer": "int",
                        "number": "float",
                        "boolean": "bool",
                    }.get(items.get("type", "Any"), "Any")
                    if item_py_type != "Any":
                        imports_needed.add("List")
                    return f"List[{item_py_type}]"
            else:
                imports_needed.add("List")
                return "List[Any]"
        else:
            py_type = {
                "string": "str",
                "integer": "int",
                "number": "float",
                "boolean": "bool",
                "null": "None",
            }.get(field_type, "Any")
            return py_type

    def _generate_model_class(
        schema: dict[str, Any], model_name: str, schema_hash: str
    ):
        properties = schema.get("properties", {})
        required = set(schema.get("required", []))
        fields = []

        for fname in sorted(properties.keys()):
            finfo = properties[fname]
            ftype = _get_field_type(finfo, fname)
            has_default = "default" in finfo
            is_required = fname in required

            if has_default:
                default_repr = _repr_default(finfo["default"])
                field_line = f"    {fname}: {ftype} = {default_repr}"
            elif not is_required:
                if not ftype.startswith(("Optional[", "Union[")):
                    ftype = f"Optional[{ftype}]"
                    imports_needed.add("Optional")
                field_line = f"    {fname}: {ftype} = None"
            else:
                field_line = f"    {fname}: {ftype}"

            fields.append(field_line)

        if not fields:
            fields.append("    pass")

        model_code = f"class {model_name}(BaseModel):\n" + "\n".join(fields)
        model_cache[schema_hash] = (model_name, model_code)

    # --- 生成函数（Google 风格 docstring）---
    function_blocks = []
    for func_name, schema in functions.items():
        properties = schema.get("properties", {})
        required_params = set(schema.get("required", []))
        func_params = []
        args_docs = []

        # 函数整体描述
        func_desc = (
            schema.get("description") or f"Auto-generated function for {func_name}."
        )

        # 构建参数列表和文档
        for param_name in sorted(properties.keys()):
            param_info = properties[param_name]
            py_type = _get_field_type(param_info, param_name)
            has_default = "default" in param_info
            is_required = param_name in required_params

            # 构建函数签名参数
            if has_default:
                default_repr = _repr_default(param_info["default"])
                param_str = f"{param_name}: {py_type} = {default_repr}"
            elif not is_required:
                if not py_type.startswith(("Optional[", "Union[")):
                    py_type = f"Optional[{py_type}]"
                    imports_needed.add("Optional")
                param_str = f"{param_name}: {py_type} = None"
            else:
                param_str = f"{param_name}: {py_type}"

            func_params.append(param_str)

            # 构建 docstring 的 Args 行
            param_desc = param_info.get("description", "Parameter for the function.")
            if has_default:
                default_val = param_info["default"]
                param_desc += f" Defaults to {_repr_default(default_val)}."
            elif not is_required:
                param_desc += " Optional."

            args_docs.append(f"        {param_name} ({py_type}): {param_desc}")

        # 组装 Google 风格 docstring
        doc_lines = [f'    """{func_desc}']
        if args_docs:
            doc_lines.append("")
            doc_lines.append("    Args:")
            doc_lines.extend(args_docs)
        doc_lines.append("")
        doc_lines.append("    Returns:")
        doc_lines.append("        None")
        doc_lines.append('    """')

        signature = f"async def {func_name}({', '.join(func_params)}):"
        full_func = f"{signature}\n" + "\n".join(doc_lines)
        function_blocks.append(full_func)

    # --- 组装最终代码 ---
    import_lines = ["from pydantic import BaseModel"]
    typing_imports = [
        t for t in ["List", "Optional", "Dict", "Any"] if t in imports_needed
    ]
    if typing_imports:
        import_lines.append(f"from typing import {', '.join(typing_imports)}")

    model_codes = [code for _, code in model_cache.values()]

    import_parts = "\n".join(import_lines)
    model_parts = "\n\n".join(model_codes)
    function_parts = "\n\n".join(function_blocks)

    return import_parts, model_parts, function_parts


if __name__ == "__main__":
    functions = {
        "send_email": {
            "description": "发送一封电子邮件给指定收件人。",
            "properties": {
                "to": {"type": "string", "description": "收件人邮箱地址"},
                "subject": {"type": "string", "description": "邮件主题"},
                "body": {"type": "string", "description": "邮件正文内容"},
                "cc": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "抄送列表",
                },
                "priority": {
                    "type": "string",
                    "enum": ["low", "normal", "high"],
                    "default": "normal",
                    "description": "邮件优先级",
                },
            },
            "required": ["to", "subject", "body"],
        },
        "register_user": {
            "description": "注册新用户，需提供用户名、邮箱和密码。",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "用户名，4-20位字母数字或下划线",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "用户邮箱地址",
                },
                "profile": {
                    "type": "object",
                    "description": "用户个人资料",
                    "properties": {
                        "bio": {"type": "string", "description": "个人简介"},
                        "age": {
                            "type": "integer",
                            "minimum": 18,
                            "description": "年龄，必须 ≥18",
                        },
                    },
                    "required": ["bio"],
                },
            },
            "required": ["username", "email", "profile"],
        },
    }

    import_parts, model_parts, function_parts = (
        batch_generate_pydantic_functions_google_docstring(functions)
    )
    print("\n\n".join([import_parts, model_parts, function_parts]))
