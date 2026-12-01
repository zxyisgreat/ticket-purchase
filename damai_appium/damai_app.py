# -*- coding: UTF-8 -*-
"""
__Author__ = "WECENG"
__Version__ = "1.0.0"
__Description__ = "大麦app抢票自动化"
__Created__ = 2023/10/26 10:27
"""
from time import sleep
from typing import Optional

from appium import webdriver
from appium.options.common.base import AppiumOptions
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.common.by import By

try:
    from .config import Config
except ImportError:
    from config import Config


def create_driver(config: Config):
    """根据配置初始化 Appium Android 驱动。"""
    device_app_info = AppiumOptions()
    device_app_info.set_capability('platformName', 'Android')
    device_app_info.set_capability('platformVersion', config.platform_version)
    device_app_info.set_capability('deviceName', config.device_name)
    device_app_info.set_capability('appPackage', 'cn.damai')
    device_app_info.set_capability('appActivity', '.launcher.splash.SplashMainActivity')
    device_app_info.set_capability('unicodeKeyboard', True)
    device_app_info.set_capability('resetKeyboard', True)
    device_app_info.set_capability('noReset', True)
    device_app_info.set_capability('newCommandTimeout', 6000)
    device_app_info.set_capability('automationName', 'UiAutomator2')

    return webdriver.Remote(config.server_url, options=device_app_info)


def run(config: Optional[Config] = None, driver=None, config_path: Optional[str] = None):
    """执行大麦 App 自动抢票流程。"""
    config = config if config is not None else Config.load_config(config_path)
    driver = driver if driver is not None else create_driver(config)

    try:
        sleep(5)

        # 设置等待时间
        driver.implicitly_wait(5)
        # 空闲时间10ms,加速
        driver.update_settings({"waitForIdleTimeout": 10})

        # 点击搜索框
        driver.find_element(by=By.ID, value='homepage_header_search_btn').click()

        # 输入搜索关键词
        driver.find_element(by=By.ID, value='header_search_v2_input').send_keys(config.keyword)

        # 点击第一个搜索结果
        driver.find_element(
            by=By.XPATH,
            value='//androidx.recyclerview.widget.RecyclerView[@resource-id="cn.damai:id/search_v2_suggest_recycler"]/android.widget.RelativeLayout[1]',
        ).click()

        # 点击结果列表的第一个
        driver.find_element(
            by=By.XPATH,
            value='(//android.widget.LinearLayout[@resource-id="cn.damai:id/ll_search_item"])[1]',
        ).click()

        status_bar_xpath = '//android.widget.FrameLayout[@resource-id="cn.damai:id/trade_project_detail_purchase_status_bar_container_fl"]'
        if driver.find_elements(by=By.XPATH, value=status_bar_xpath):
            # 城市选择
            for city in driver.find_elements(by=By.ID, value='tv_tour_city'):
                if config.city in city.text:
                    city.click()
                    break
            # 日期选择
            for date in driver.find_elements(by=By.ID, value='tv_tour_time'):
                if config.date in date.text:
                    date.click()
                    break

        while driver.find_elements(by=By.XPATH, value=status_bar_xpath):
            buy_btn = driver.find_element(
                by=By.XPATH,
                value='//android.widget.TextView[@resource-id="cn.damai:id/tv_left_main_text"]',
            ).text
            if buy_btn == '立即购买':
                # 点击立即购买
                driver.find_element(
                    by=By.XPATH,
                    value=f'{status_bar_xpath}/android.widget.LinearLayout',
                ).click()
                # 票价选择
                if driver.find_elements(by=By.ID, value='project_detail_perform_price_flowlayout'):
                    for price in driver.find_elements(
                        by=By.XPATH,
                        value='//android.widget.TextView[@resource-id="cn.damai:id/item_text"]',
                    ):
                        if config.price in price.text:
                            price.click()
                            break
                # 数量选择
                if driver.find_elements(by=By.ID, value='layout_num') and config.users:
                    for _ in range(len(config.users) - 1):
                        driver.find_element(by=By.ID, value='img_jia').click()
                # 确认
                if driver.find_elements(by=By.ID, value='btn_buy'):
                    driver.find_element(by=By.ID, value='btn_buy').click()
                # 选择人员
                if driver.find_elements(by=By.ID, value='recycler_main') and config.users:
                    identity_elements = driver.find_elements(
                        AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("身份证")'
                    )
                    parent_elements = [element.parent for element in identity_elements]
                    for user in config.users:
                        matched = False
                        for user_element in parent_elements:
                            user_select_list = user_element.find_elements(
                                AppiumBy.ANDROID_UIAUTOMATOR,
                                f'new UiSelector().textContains("{user}")',
                            )
                            if user_select_list:
                                user_select_list[0].click()
                                matched = True
                                break
                        if not matched:
                            print(f"未找到观演人: {user}")
                # 提交订单
                if (
                    driver.find_elements(
                        by=AppiumBy.ANDROID_UIAUTOMATOR,
                        value='new UiSelector().text("提交订单")',
                    )
                    and config.if_commit_order
                ):
                    driver.find_element(
                        by=AppiumBy.ANDROID_UIAUTOMATOR,
                        value='new UiSelector().text("提交订单")',
                    ).click()
            elif buy_btn == '预约抢票':
                # 预约购票
                driver.find_element(
                    by=By.XPATH,
                    value=f'{status_bar_xpath}/android.widget.LinearLayout',
                ).click()

                # 日期选择
                if driver.find_elements(by=By.ID, value='project_detail_perform_flowlayout'):
                    for date in driver.find_elements(
                        by=By.XPATH,
                        value='//android.widget.TextView[@resource-id="cn.damai:id/item_text"]',
                    ):
                        if config.date in date.text:
                            date.click()
                            break

                # 票价选择
                if driver.find_elements(by=By.ID, value='project_detail_perform_price_flowlayout'):
                    for price in driver.find_elements(
                        by=By.XPATH,
                        value='//android.widget.TextView[@resource-id="cn.damai:id/item_text"]',
                    ):
                        if config.price in price.text:
                            price.click()
                            break
                # 提交
                if driver.find_elements(by=By.ID, value='btn_buy_bottom_div_line'):
                    driver.find_element(
                        by=By.XPATH,
                        value='//android.view.View[@resource-id="cn.damai:id/btn_buy_bottom_div_line"]/..',
                    ).click()
            elif buy_btn == '已预约':
                break
            else:
                # 模拟下拉刷新
                driver.swipe(500, 400, 500, 2000, 300)
                sleep(0.1)
    finally:
        driver.quit()


if __name__ == "__main__":
    run()
