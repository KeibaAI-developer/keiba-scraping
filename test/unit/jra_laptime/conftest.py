"""jra_laptimeテスト共通設定

jra_laptimeテストで使用する共通のヘルパー関数を定義する。
"""

import os
from unittest.mock import MagicMock

from scraping.jra_laptime import JraLaptimeScraper

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "pdf")

# 2026年ジャパンカップ（2026年5回東京8日12R、2400m、18頭）の各馬ラップタイムのPDF
FIXTURE_JC_2026 = "jra_laptime_2026_jc.pdf"


def load_pdf(fixture_filename: str) -> bytes:
    """フィクスチャPDFを読み込んで返す

    Args:
        fixture_filename (str): フィクスチャファイル名

    Returns:
        bytes: PDFの中身
    """
    with open(os.path.join(FIXTURES_DIR, fixture_filename), "rb") as f:
        return f.read()


def create_scraper_with_mock(content: bytes) -> tuple[JraLaptimeScraper, MagicMock]:
    """PDFを返すモックから2026年ジャパンカップのJraLaptimeScraperを生成する

    Args:
        content (bytes): PDFの中身

    Returns:
        tuple[JraLaptimeScraper, MagicMock]: スクレイパーとsessionのモック
    """
    response = MagicMock()
    response.content = content
    mock_session = MagicMock()
    mock_session.get.return_value = response
    return JraLaptimeScraper(2026, 5, "05", 8, 12, session=mock_session), mock_session
