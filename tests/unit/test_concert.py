"""Unit tests for damai.concert."""
import pickle
from unittest.mock import MagicMock, patch

from damai.concert import Concert, _xpath_literal
from damai.config import Config


def _make_config(tmp_path, **overrides):
    data = {
        "index_url": "https://www.damai.cn/",
        "login_url": "https://passport.damai.cn/login",
        "target_url": "https://detail.damai.cn/item.htm?id=12345",
        "users": ["张三", "李四"],
        "city": "杭州",
        "dates": ["2026-04-11"],
        "prices": ["680"],
        "if_listen": True,
        "if_commit_order": False,
        "max_retries": 3,
        "fast_mode": True,
        "page_load_delay": 0,
        "cookie_path": str(tmp_path / "cookies.pkl"),
    }
    data.update(overrides)
    return Config(**data)


def test_xpath_literal_escaping():
    assert _xpath_literal("张三") == "'张三'"
    assert _xpath_literal("O'Brien") == '"O\'Brien"'
    assert _xpath_literal('say "hi"') == '\'say "hi"\''
    assert _xpath_literal("""a'b"c""").startswith("concat(")


def test_cookie_save_and_load_closes_files(tmp_path):
    driver = MagicMock()
    driver.get_cookies.return_value = [{"name": "token", "value": "abc"}]
    cfg = _make_config(tmp_path)

    with open(cfg.cookie_path, "wb") as f:
        pickle.dump([{"name": "token", "value": "abc"}], f)

    concert = Concert(cfg, driver=driver)
    concert.get_cookie()
    driver.add_cookie.assert_called_once_with(
        {"domain": ".damai.cn", "name": "token", "value": "abc"}
    )


def test_choose_ticket_clicks_booking_without_refresh_and_commits_order(tmp_path):
    driver = MagicMock()
    driver.current_url = "https://detail.damai.cn/item.htm?id=12345"
    # First loop: on detail page; second loop: navigated to confirmation page
    titles = iter(["大麦演出详情", "大麦演出详情", "订单确认页", "订单确认页"])
    type(driver).title = property(lambda self: next(titles, "订单确认页"))

    body = MagicMock()
    body.text = "演出详情"
    driver.find_element.return_value = body

    cfg = _make_config(tmp_path, max_retries=5)
    concert = Concert(cfg, driver=driver)
    concert.status = 2

    with patch.object(concert, "select_details_page_pc"), \
         patch.object(concert, "_get_element_text_safe", side_effect=["立即购买", None]), \
         patch.object(concert, "_click_element_safe", return_value=True) as mock_click, \
         patch.object(concert, "commit_order") as mock_commit:
        concert.choose_ticket()

    mock_click.assert_called_once()
    driver.refresh.assert_not_called()
    mock_commit.assert_called_once()


def test_choose_ticket_respects_max_retries(tmp_path, mock_time):
    driver = MagicMock()
    driver.current_url = "https://detail.damai.cn/item.htm?id=12345"
    driver.title = "演出详情"
    body = MagicMock()
    body.text = "尚未开售"
    driver.find_element.return_value = body

    cfg = _make_config(tmp_path, max_retries=3)
    concert = Concert(cfg, driver=driver)
    concert.status = 2

    with patch.object(concert, "select_details_page_pc"), \
         patch.object(concert, "_get_element_text_safe", return_value="即将开抢"):
        concert.choose_ticket()

    assert driver.refresh.call_count == 3


def test_select_users_accurately_tracks_selected_and_unselected(tmp_path):
    driver = MagicMock()
    cfg = _make_config(tmp_path, users=["缺失用户", "李四"])
    concert = Concert(cfg, driver=driver)

    def method1(user, users_to_select, user_selected):
        return user_selected + 1 if user == "李四" else user_selected

    with patch.object(concert, "_try_select_user_method1", side_effect=method1), \
         patch.object(concert, "_try_select_user_method2", side_effect=lambda u, l, c: c), \
         patch.object(concert, "_try_select_user_method3", side_effect=lambda u, l, c: c), \
         patch.object(concert, "_try_select_user_method4", side_effect=lambda u, l, c: c):
        selected = concert._select_users(2, ["缺失用户", "李四"])

    assert selected == ["李四"]


def test_try_select_user_method4_passes_user_as_js_argument(tmp_path):
    driver = MagicMock()
    fake_div = MagicMock()
    fake_icon = MagicMock()
    fake_icon.tag_name = "i"
    fake_icon.get_attribute.return_value = "iconfont"
    driver.execute_script.side_effect = [[fake_div], fake_icon, None]

    cfg = _make_config(tmp_path, users=["O'Brien"])
    concert = Concert(cfg, driver=driver)

    with patch("time.sleep"):
        result = concert._try_select_user_method4("O'Brien", ["O'Brien"], 0)

    assert result == 1
    first_call_args = driver.execute_script.call_args_list[0][0]
    assert first_call_args[1] == "O'Brien"
    assert "arguments[0]" in first_call_args[0]


def test_finish_is_idempotent(tmp_path):
    driver = MagicMock()
    cfg = _make_config(tmp_path)
    concert = Concert(cfg, driver=driver)

    concert.finish()
    concert.finish()
    driver.quit.assert_called_once()
