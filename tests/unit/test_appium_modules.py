"""Unit tests for damai_appium config and automation modules."""
import sys
import types
from unittest.mock import MagicMock, patch

import pytest

from damai_appium.config import Config, ConfigError, strip_jsonc_comments


def _install_fake_appium(monkeypatch):
    """Install lightweight fake appium modules so damai_appium can be tested without Appium installed."""
    appium_mod = types.ModuleType("appium")
    webdriver_mod = types.ModuleType("appium.webdriver")
    webdriver_mod.Remote = MagicMock()
    appium_mod.webdriver = webdriver_mod

    options_mod = types.ModuleType("appium.options")
    common_mod = types.ModuleType("appium.options.common")
    base_mod = types.ModuleType("appium.options.common.base")

    class FakeAppiumOptions:
        def __init__(self):
            self.caps = {}

        def set_capability(self, k, v):
            self.caps[k] = v

        def load_capabilities(self, caps):
            self.caps.update(caps)

    base_mod.AppiumOptions = FakeAppiumOptions

    wd_common_mod = types.ModuleType("appium.webdriver.common")
    appiumby_mod = types.ModuleType("appium.webdriver.common.appiumby")

    class FakeAppiumBy:
        ANDROID_UIAUTOMATOR = "-android uiautomator"

    appiumby_mod.AppiumBy = FakeAppiumBy

    for name, mod in [
        ("appium", appium_mod),
        ("appium.webdriver", webdriver_mod),
        ("appium.options", options_mod),
        ("appium.options.common", common_mod),
        ("appium.options.common.base", base_mod),
        ("appium.webdriver.common", wd_common_mod),
        ("appium.webdriver.common.appiumby", appiumby_mod),
    ]:
        monkeypatch.setitem(sys.modules, name, mod)


def test_strip_jsonc_comments_preserves_urls_and_strips_comments():
    raw = """
    {
      // 单行注释
      "server_url": "http://127.0.0.1:4723", // 行尾注释
      /* 多行
         注释 */
      "keyword": "test /* not a comment */ // also not"
    }
    """
    cleaned = strip_jsonc_comments(raw)
    import json
    parsed = json.loads(cleaned)
    assert parsed["server_url"] == "http://127.0.0.1:4723"
    assert parsed["keyword"] == "test /* not a comment */ // also not"


def test_appium_config_load_jsonc_and_defaults(tmp_path):
    cfg_file = tmp_path / "config.jsonc"
    cfg_file.write_text(
        """
        {
          // Appium server
          "server_url": "http://127.0.0.1:4723",
          "users": ["张三", "李四"],
          "city": "深圳",
          "price": "799元"
        }
        """,
        encoding="utf-8",
    )
    cfg = Config.load_config(cfg_file)
    assert cfg.server_url == "http://127.0.0.1:4723"
    assert cfg.price_index == 0
    assert cfg.if_commit_order is False
    assert cfg.platform_version == "10"
    assert cfg.device_name == "emulator-5554"
    assert cfg.max_retries == 3


def test_appium_config_validation_errors():
    with pytest.raises(ConfigError, match="缺少必需字段"):
        Config.from_dict({"server_url": "http://127.0.0.1:4723"})

    with pytest.raises(ConfigError, match="server_url"):
        Config.from_dict({"server_url": "invalid", "users": ["张三"], "city": "深圳"})

    with pytest.raises(ConfigError, match="price_index"):
        Config.from_dict({"server_url": "http://127.0.0.1:4723", "users": ["张三"], "city": "深圳", "price_index": -1})


def test_damai_bot_respects_if_commit_order_false(monkeypatch, mock_time):
    _install_fake_appium(monkeypatch)
    sys.modules.pop("damai_appium.damai_app_v2", None)
    from damai_appium.damai_app_v2 import DamaiBot

    cfg = Config(
        server_url="http://127.0.0.1:4723",
        keyword="测试",
        users=["张三"],
        city="深圳",
        date="12.06",
        price="799元",
        price_index=1,
        if_commit_order=False,
    )
    driver = MagicMock()
    driver.find_elements.return_value = []

    bot = DamaiBot(config=cfg, driver=driver)
    with patch.object(bot, "smart_wait_and_click", return_value=True) as mock_smart, \
         patch.object(bot, "_select_price", return_value=True), \
         patch.object(bot, "ultra_fast_click", return_value=True), \
         patch.object(bot, "ultra_batch_click"):
        ok = bot.run_ticket_grabbing()

    assert ok is True
    # smart_wait_and_click called only for city + book (NOT submit!)
    assert mock_smart.call_count == 2
    driver.quit.assert_called_once()


def test_damai_bot_select_price_falls_back_to_text(monkeypatch):
    _install_fake_appium(monkeypatch)
    sys.modules.pop("damai_appium.damai_app_v2", None)
    from damai_appium.damai_app_v2 import DamaiBot

    cfg = Config(
        server_url="http://127.0.0.1:4723",
        keyword="测试",
        users=["张三"],
        city="深圳",
        date="12.06",
        price="799元",
        price_index=1,
    )
    driver = MagicMock()
    bot = DamaiBot(config=cfg, driver=driver)
    bot.wait = MagicMock()
    bot.wait.until.side_effect = RuntimeError("container not found")

    with patch.object(bot, "smart_wait_and_click", return_value=True) as mock_smart:
        assert bot._select_price() is True
    mock_smart.assert_called_once()


def test_damai_app_import_does_not_connect_and_run_quits_driver(monkeypatch, mock_time):
    _install_fake_appium(monkeypatch)
    sys.modules.pop("damai_appium.damai_app", None)
    from damai_appium import damai_app

    # Importing did not invoke webdriver.Remote
    assert sys.modules["appium.webdriver"].Remote.call_count == 0

    cfg = Config(
        server_url="http://127.0.0.1:4723",
        keyword="测试",
        users=["张三", "李四"],
        city="深圳",
        date="12.06",
        price="799元",
        if_commit_order=False,
    )
    driver = MagicMock()
    driver.find_elements.return_value = []

    damai_app.run(config=cfg, driver=driver)
    driver.quit.assert_called_once()
