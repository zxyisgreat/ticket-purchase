"""Unit tests for damai.check_environment and damai.quick_diagnosis."""
import json

from damai import check_environment, quick_diagnosis


def test_check_python_version_passes():
    assert check_environment.check_python_version() is True


def test_check_config_file_valid_and_invalid(tmp_path):
    valid_path = tmp_path / "config.json"
    valid_path.write_text(
        json.dumps(
            {
                "index_url": "https://www.damai.cn/",
                "login_url": "https://passport.damai.cn/login",
                "target_url": "https://detail.damai.cn/item.htm?id=1",
                "users": ["张三"],
            }
        ),
        encoding="utf-8",
    )
    assert check_environment.check_config_file(valid_path) is True

    invalid_path = tmp_path / "invalid.json"
    invalid_path.write_text(json.dumps({"index_url": "https://www.damai.cn/"}), encoding="utf-8")
    assert check_environment.check_config_file(invalid_path) is False
    assert check_environment.check_config_file(tmp_path / "missing.json") is False


def test_quick_diagnosis_main_success(monkeypatch):
    monkeypatch.setattr(quick_diagnosis, "check_chrome", lambda: "136")
    monkeypatch.setattr(quick_diagnosis, "check_chromedriver", lambda v: True)
    monkeypatch.setattr(quick_diagnosis, "check_autoinstaller", lambda: True)
    assert quick_diagnosis.main() == 0


def test_quick_diagnosis_main_failure(monkeypatch):
    monkeypatch.setattr(quick_diagnosis, "check_chrome", lambda: "136")
    monkeypatch.setattr(quick_diagnosis, "check_chromedriver", lambda v: False)
    monkeypatch.setattr(quick_diagnosis, "check_autoinstaller", lambda: False)
    assert quick_diagnosis.main() == 1
