"""Unit tests for damai.config and damai.damai."""
import json
from unittest.mock import MagicMock, patch

import pytest

from damai import damai as damai_cli
from damai.config import Config, ConfigError


def _valid_config_dict():
    return {
        "index_url": "https://www.damai.cn/",
        "login_url": "https://passport.damai.cn/login",
        "target_url": "https://detail.damai.cn/item.htm?id=12345",
        "users": ["张三", "李四"],
        "city": "杭州",
        "dates": ["2026-04-11"],
        "prices": ["680"],
        "if_listen": True,
        "if_commit_order": False,
        "max_retries": 5,
    }


def test_config_from_dict_valid_and_defaults():
    data = {
        "index_url": "https://www.damai.cn/",
        "login_url": "https://passport.damai.cn/login",
        "target_url": "https://detail.damai.cn/item.htm?id=1",
        "users": [" 张三 "],
        "date": "2026-04-11",
        "price": 680,
    }
    cfg = Config.from_dict(data)
    assert cfg.users == ["张三"]
    assert cfg.dates == ["2026-04-11"]
    assert cfg.prices == ["680"]
    assert cfg.if_listen is True
    assert cfg.if_commit_order is False
    assert cfg.max_retries == 1000
    assert cfg.fast_mode is True
    assert cfg.page_load_delay == 2


@pytest.mark.parametrize(
    "mutator,expected_msg",
    [
        (lambda d: d.pop("target_url"), "缺少必需字段"),
        (lambda d: d.update(target_url="ftp://invalid"), "有效的 http/https URL"),
        (lambda d: d.update(users=[]), "users 必须是非空的字符串列表"),
        (lambda d: d.update(users=["  "]), "users 必须是非空的字符串列表"),
        (lambda d: d.update(dates="2026-04-11"), "dates 必须是列表"),
        (lambda d: d.update(prices="680"), "prices 必须是列表"),
        (lambda d: d.update(max_retries=0), "max_retries 必须是正整数"),
        (lambda d: d.update(max_retries=True), "max_retries 必须是正整数"),
        (lambda d: d.update(page_load_delay=-1), "page_load_delay 必须是非负数"),
    ],
)
def test_config_from_dict_validation_errors(mutator, expected_msg):
    data = _valid_config_dict()
    mutator(data)
    with pytest.raises(ConfigError, match=expected_msg):
        Config.from_dict(data)


def test_config_from_file_success_and_errors(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(_valid_config_dict(), ensure_ascii=False), encoding="utf-8")

    cfg = Config.from_file(cfg_path)
    assert cfg.city == "杭州"
    assert cfg.max_retries == 5

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ConfigError, match="JSON 格式错误"):
        Config.from_file(bad_json)

    with pytest.raises(FileNotFoundError):
        Config.from_file(tmp_path / "missing.json")


def test_parse_args():
    args = damai_cli.parse_args(["--config", "custom.json", "--stay-seconds", "10"])
    assert args.config_path == "custom.json"
    assert args.stay_seconds == 10


def test_check_config_file_exits_on_missing(tmp_path):
    with pytest.raises(SystemExit) as exc:
        damai_cli.check_config_file(str(tmp_path / "nonexistent.json"))
    assert exc.value.code == 1


def test_grab_always_calls_finish(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(_valid_config_dict(), ensure_ascii=False), encoding="utf-8")

    mock_concert = MagicMock()
    with patch.object(damai_cli, "Concert", return_value=mock_concert):
        damai_cli.grab(config_path=str(cfg_path), stay_seconds=0)

    mock_concert.enter_concert.assert_called_once()
    mock_concert.choose_ticket.assert_called_once()
    mock_concert.finish.assert_called_once()


def test_grab_calls_finish_on_keyboard_interrupt(tmp_path):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(_valid_config_dict(), ensure_ascii=False), encoding="utf-8")

    mock_concert = MagicMock()
    mock_concert.choose_ticket.side_effect = KeyboardInterrupt()
    with patch.object(damai_cli, "Concert", return_value=mock_concert):
        damai_cli.grab(config_path=str(cfg_path), stay_seconds=0)

    mock_concert.finish.assert_called_once()
