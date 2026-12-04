"""create_chrome_driverの単体テスト"""

from unittest.mock import MagicMock, patch

import pytest

from scraping.config import ScrapingConfig
from scraping.exceptions import DriverError
from scraping.utils import create_chrome_driver

# headless ChromeのUser-Agent
_HEADLESS_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) HeadlessChrome/154.0.0.0 Safari/537.36"
)


def _make_driver(user_agent: str) -> MagicMock:
    """navigator.userAgentとしてuser_agentを返すドライバーのモックを返す"""
    driver = MagicMock()
    driver.execute_script.return_value = user_agent
    return driver


# 正常系
def test_create_chrome_driver_overrides_user_agent() -> None:
    """HeadlessChromeをChromeに置き換えたUser-Agentを設定すること"""
    driver = _make_driver(_HEADLESS_USER_AGENT)
    with patch("scraping.utils.webdriver.Chrome", return_value=driver):
        result = create_chrome_driver(ScrapingConfig(chrome_driver_path=None))

    assert result is driver
    expected = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"
    )
    driver.execute_cdp_cmd.assert_called_once_with(
        "Network.setUserAgentOverride", {"userAgent": expected}
    )
    driver.quit.assert_not_called()


def test_create_chrome_driver_uses_chrome_driver_path() -> None:
    """chrome_driver_pathを指定するとそのパスのドライバーを起動すること"""
    driver = _make_driver(_HEADLESS_USER_AGENT)
    with (
        patch("scraping.utils.Service") as mock_service,
        patch("scraping.utils.webdriver.Chrome", return_value=driver),
    ):
        create_chrome_driver(ScrapingConfig(chrome_driver_path="/usr/bin/chromedriver"))

    mock_service.assert_called_once_with("/usr/bin/chromedriver")


# 準正常系
def test_create_chrome_driver_startup_failure_raises_driver_error() -> None:
    """ChromeDriverの起動に失敗した場合はDriverErrorを送出すること"""
    with (
        patch("scraping.utils.webdriver.Chrome", side_effect=Exception("not found")),
        pytest.raises(DriverError, match="ChromeDriverの起動に失敗しました: not found"),
    ):
        create_chrome_driver(ScrapingConfig(chrome_driver_path=None))


def test_create_chrome_driver_without_headless_chrome_raises_driver_error() -> None:
    """User-AgentにHeadlessChromeが含まれない場合はDriverErrorを送出してドライバーを終了すること"""
    user_agent = "Mozilla/5.0 (X11; Linux x86_64) Chrome/154.0.0.0 Safari/537.36"
    driver = _make_driver(user_agent)
    with (
        patch("scraping.utils.webdriver.Chrome", return_value=driver),
        pytest.raises(DriverError, match="User-AgentにHeadlessChromeが含まれていません"),
    ):
        create_chrome_driver(ScrapingConfig(chrome_driver_path=None))

    driver.execute_cdp_cmd.assert_not_called()
    driver.quit.assert_called_once_with()


def test_create_chrome_driver_cdp_failure_raises_driver_error() -> None:
    """User-Agentの上書きに失敗した場合はDriverErrorを送出してドライバーを終了すること"""
    driver = _make_driver(_HEADLESS_USER_AGENT)
    driver.execute_cdp_cmd.side_effect = Exception("cdp error")
    with (
        patch("scraping.utils.webdriver.Chrome", return_value=driver),
        pytest.raises(DriverError, match="User-Agentの設定に失敗しました: cdp error"),
    ):
        create_chrome_driver(ScrapingConfig(chrome_driver_path=None))

    driver.quit.assert_called_once_with()


def test_create_chrome_driver_quit_failure_keeps_driver_error() -> None:
    """User-Agentの設定後にドライバーの終了も失敗した場合もDriverErrorを送出すること"""
    driver = _make_driver(_HEADLESS_USER_AGENT)
    driver.execute_cdp_cmd.side_effect = Exception("cdp error")
    driver.quit.side_effect = Exception("quit error")
    with (
        patch("scraping.utils.webdriver.Chrome", return_value=driver),
        pytest.raises(DriverError, match="User-Agentの設定に失敗しました: cdp error"),
    ):
        create_chrome_driver(ScrapingConfig(chrome_driver_path=None))
