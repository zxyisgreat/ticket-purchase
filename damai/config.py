# -*- coding: UTF-8 -*-
"""
__Author__ = "WECENG"
__Version__ = "1.0.0"
__Description__ = "配置类"
__Created__ = 2023/10/11 18:01
"""


import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


DEFAULT_CONFIG_FILENAME = "config.json"


class ConfigError(ValueError):
    """配置文件校验失败异常。"""


class Config:

    def __init__(
        self,
        index_url: str,
        login_url: str,
        target_url: str,
        users: List[str],
        city: Optional[str] = None,
        dates: Optional[List[str]] = None,
        prices: Optional[List[str]] = None,
        if_listen: bool = True,
        if_commit_order: bool = False,
        max_retries: int = 1000,
        fast_mode: bool = True,
        page_load_delay: float = 2,
        cookie_path: str = "damai_cookies.pkl",
    ):
        self.index_url = index_url
        self.login_url = login_url
        self.target_url = target_url
        self.users = users
        self.city = city
        self.dates = dates or []
        self.prices = prices or []
        self.if_listen = if_listen
        self.if_commit_order = if_commit_order
        self.max_retries = max_retries
        self.fast_mode = fast_mode  # 快速模式：减少等待时间和调试输出
        self.page_load_delay = page_load_delay  # 订单确认页加载等待时间（秒）
        self.cookie_path = cookie_path

    @staticmethod
    def resolve_config_path(config_path: Optional[Union[str, Path]] = None) -> Path:
        """解析配置文件路径：优先使用显式路径，其次当前目录，最后回退到 damai 包目录。"""
        if config_path is not None:
            return Path(config_path)

        cwd_candidate = Path.cwd() / DEFAULT_CONFIG_FILENAME
        if cwd_candidate.exists():
            return cwd_candidate

        package_candidate = Path(__file__).resolve().parent / DEFAULT_CONFIG_FILENAME
        if package_candidate.exists():
            return package_candidate

        return cwd_candidate

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """从字典校验并构造 Config 实例。"""
        if not isinstance(data, dict):
            raise ConfigError("配置文件根节点必须是 JSON 对象")

        required_fields = ["index_url", "login_url", "target_url", "users"]
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise ConfigError(f"配置文件缺少必需字段: {', '.join(missing_fields)}")

        for url_field in ("index_url", "login_url", "target_url"):
            value = data[url_field]
            if not isinstance(value, str) or not value.startswith(("http://", "https://")):
                raise ConfigError(f"配置字段 {url_field} 必须是有效的 http/https URL")

        users = data["users"]
        if not isinstance(users, list) or not users or not all(isinstance(u, str) and u.strip() for u in users):
            raise ConfigError("配置字段 users 必须是非空的字符串列表")

        dates = data.get("dates")
        if dates is None and "date" in data:
            dates = [data["date"]] if isinstance(data["date"], str) else data["date"]
        if dates is not None and not isinstance(dates, list):
            raise ConfigError("配置字段 dates 必须是列表")

        prices = data.get("prices")
        if prices is None and "price" in data:
            prices = [str(data["price"])]
        if prices is not None and not isinstance(prices, list):
            raise ConfigError("配置字段 prices 必须是列表")

        max_retries = data.get("max_retries", 1000)
        if not isinstance(max_retries, int) or isinstance(max_retries, bool) or max_retries <= 0:
            raise ConfigError("配置字段 max_retries 必须是正整数")

        page_load_delay = data.get("page_load_delay", 2)
        if not isinstance(page_load_delay, (int, float)) or isinstance(page_load_delay, bool) or page_load_delay < 0:
            raise ConfigError("配置字段 page_load_delay 必须是非负数")

        return cls(
            index_url=data["index_url"],
            login_url=data["login_url"],
            target_url=data["target_url"],
            users=[u.strip() for u in users],
            city=data.get("city"),
            dates=[str(d) for d in (dates or [])],
            prices=[str(p) for p in (prices or [])],
            if_listen=bool(data.get("if_listen", True)),
            if_commit_order=bool(data.get("if_commit_order", False)),
            max_retries=max_retries,
            fast_mode=bool(data.get("fast_mode", True)),
            page_load_delay=page_load_delay,
            cookie_path=data.get("cookie_path", "damai_cookies.pkl"),
        )

    @classmethod
    def from_file(cls, config_path: Optional[Union[str, Path]] = None) -> "Config":
        """从 JSON 配置文件加载并校验配置。"""
        resolved_path = cls.resolve_config_path(config_path)
        if not resolved_path.exists():
            raise FileNotFoundError(f"未找到配置文件: {resolved_path}")

        try:
            with open(resolved_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigError(f"配置文件 JSON 格式错误: {e}") from e

        return cls.from_dict(data)
