# -*- coding: UTF-8 -*-
"""
__Author__ = "WECENG"
__Version__ = "1.0.0"
__Description__ = "配置类"
__Created__ = 2023/10/27 09:54
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class ConfigError(ValueError):
    """Appium 配置文件校验失败异常。"""


def strip_jsonc_comments(text: str) -> str:
    """移除 JSONC 中的 // 单行注释与 /* */ 多行注释，保留字符串字面量内容。"""
    result = []
    i = 0
    length = len(text)
    in_string = False
    escaped = False

    while i < length:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < length else ""

        if in_string:
            result.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            in_string = True
            result.append(ch)
            i += 1
        elif ch == "/" and nxt == "/":
            i += 2
            while i < length and text[i] not in ("\n", "\r"):
                i += 1
        elif ch == "/" and nxt == "*":
            i += 2
            while i + 1 < length and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            result.append(ch)
            i += 1

    return "".join(result)


class Config:
    def __init__(
        self,
        server_url: str,
        keyword: str,
        users: List[str],
        city: str,
        date: str,
        price: str,
        price_index: int = 0,
        if_commit_order: bool = False,
        platform_version: str = "10",
        device_name: str = "emulator-5554",
        max_retries: int = 3,
    ):
        self.server_url = server_url
        self.keyword = keyword
        self.users = users
        self.city = city
        self.date = date
        self.price = price
        self.price_index = price_index
        self.if_commit_order = if_commit_order
        self.platform_version = platform_version
        self.device_name = device_name
        self.max_retries = max_retries

    @staticmethod
    def resolve_config_path(config_path: Optional[Union[str, Path]] = None) -> Path:
        """解析 Appium 配置文件路径：优先显式路径，其次当前目录，最后回退到 damai_appium 目录。"""
        if config_path is not None:
            return Path(config_path)

        package_dir = Path(__file__).resolve().parent
        candidates = [
            Path.cwd() / "config.jsonc",
            Path.cwd() / "config.json",
            package_dir / "config.jsonc",
            package_dir / "config.json",
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        return candidates[0]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """从字典校验并构造 Config 实例。"""
        if not isinstance(data, dict):
            raise ConfigError("配置文件根节点必须是 JSON 对象")

        required_fields = ["server_url", "users", "city"]
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise ConfigError(f"配置文件缺少必需字段: {', '.join(missing_fields)}")

        server_url = data["server_url"]
        if not isinstance(server_url, str) or not server_url.startswith(("http://", "https://")):
            raise ConfigError("配置字段 server_url 必须是有效的 http/https URL")

        users = data["users"]
        if not isinstance(users, list) or not users or not all(isinstance(u, str) and u.strip() for u in users):
            raise ConfigError("配置字段 users 必须是非空的字符串列表")

        price_index = data.get("price_index", 0)
        if not isinstance(price_index, int) or isinstance(price_index, bool) or price_index < 0:
            raise ConfigError("配置字段 price_index 必须是非负整数")

        max_retries = data.get("max_retries", 3)
        if not isinstance(max_retries, int) or isinstance(max_retries, bool) or max_retries <= 0:
            raise ConfigError("配置字段 max_retries 必须是正整数")

        return cls(
            server_url=server_url,
            keyword=str(data.get("keyword", "")),
            users=[u.strip() for u in users],
            city=str(data["city"]),
            date=str(data.get("date", "")),
            price=str(data.get("price", "")),
            price_index=price_index,
            if_commit_order=bool(data.get("if_commit_order", False)),
            platform_version=str(data.get("platform_version", "10")),
            device_name=str(data.get("device_name", "emulator-5554")),
            max_retries=max_retries,
        )

    @classmethod
    def load_config(cls, config_path: Optional[Union[str, Path]] = None) -> "Config":
        """从 JSON/JSONC 配置文件加载并校验配置。"""
        resolved_path = cls.resolve_config_path(config_path)
        if not resolved_path.exists():
            raise FileNotFoundError(f"未找到配置文件: {resolved_path}")

        with open(resolved_path, "r", encoding="utf-8") as config_file:
            raw_text = config_file.read()

        try:
            cleaned = strip_jsonc_comments(raw_text)
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ConfigError(f"配置文件 JSON/JSONC 格式错误: {e}") from e

        return cls.from_dict(data)