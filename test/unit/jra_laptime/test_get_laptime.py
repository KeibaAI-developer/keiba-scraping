"""JraLaptimeScraper.get_laptime の単体テスト

2026年ジャパンカップのPDFを読み、PDFの表と同じ値になることを確かめる。
OCRは時間がかかるため、PDFを1回だけ読んだ結果をモジュール内で使い回す。
"""

from typing import Any
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest
import requests
from rapidocr_onnxruntime import RapidOCR

from scraping.config import JRA_LAPTIME_LEADING_COLUMNS, JRA_LAPTIME_TRAILING_COLUMNS
from scraping.exceptions import NetworkError, PageNotFoundError, ParseError
from scraping.jra_laptime import JraLaptimeScraper

from .conftest import FIXTURE_JC_2026, create_scraper_with_mock, load_pdf

_LAP_COLUMNS = [f"{distance}m" for distance in range(200, 2401, 200)]

# PDFの表の、着順の順の馬番と区間ラップ
_EXPECTED_UMABAN = [8, 9, 16, 6, 4, 17, 14, 1, 10, 12, 3, 7, 18, 11, 2, 5, 15, 13]
_EXPECTED_FIRST_LAPS = [13.3, 11.8, 11.8, 12.0, 11.9, 11.9, 12.2, 12.0, 11.4, 11.4, 11.2, 11.8]
_EXPECTED_LAST_LAPS = [13.8, 12.2, 12.1, 12.0, 12.0, 12.2, 11.8, 11.8, 11.5, 11.6, 12.5, 15.2]
# 1着・11着・18着の走破タイム以降の値（11着は1000m通過が1分を切る）
_EXPECTED_TRAILING = {
    1: [142.7, 36.9, 60.8, 45.8, 34.4, 23.0, 62.8, 65.1],
    11: [144.1, 36.0, 59.9, 48.0, 36.4, 24.8, 65.2, 62.8],
    18: [148.7, 38.1, 62.1, 50.8, 39.3, 27.7, 61.0, 63.1],
}


@pytest.fixture(scope="module")
def laptime() -> pd.DataFrame:
    """2026年ジャパンカップのPDFを読んだ結果"""
    scraper, _ = create_scraper_with_mock(load_pdf(FIXTURE_JC_2026))
    return scraper.get_laptime()


class _AlteredOcr:
    """RapidOCR の読み取り結果のうち、ある文字列の最初の1つだけを差し替えるOCR

    new が None の場合は、その文字列を読み落としたことにする。
    """

    def __init__(self, old: str, new: str | None) -> None:
        self._engine = RapidOCR()
        self._old = old
        self._new = new
        self._replaced = False

    def __call__(self, image: np.ndarray, **kwargs: Any) -> tuple[Any, Any]:
        result, elapse = self._engine(image, **kwargs)
        altered = []
        for points, text, score in result or []:
            if text == self._old and not self._replaced:
                self._replaced = True
                if self._new is None:
                    continue
                text = self._new
            altered.append([points, text, score])
        return altered, elapse


# 正常系
def test_get_laptime_requests_pdf_url() -> None:
    """開催年・回・競馬場・日目・レース番号から作ったURLのPDFを取得すること"""
    scraper, mock_session = create_scraper_with_mock(load_pdf(FIXTURE_JC_2026))
    with patch("scraping.jra_laptime._parse_pdf"):
        scraper.get_laptime()
    url = mock_session.get.call_args.args[0]
    assert url == "https://www.jra.go.jp/datafile/seiseki/laptime/2026/lap_2026-05tokyo08_12.pdf"


def test_get_laptime_columns(laptime: pd.DataFrame) -> None:
    """着順・馬番、区間ラップの見出しの列、走破タイム以降の列の順に並ぶこと"""
    assert list(laptime.columns) == (
        JRA_LAPTIME_LEADING_COLUMNS + _LAP_COLUMNS + JRA_LAPTIME_TRAILING_COLUMNS
    )


def test_get_laptime_ranks_and_umaban(laptime: pd.DataFrame) -> None:
    """着順の順に18頭の着順と馬番を読むこと（色の付いた枠の白抜きの馬番を含む）"""
    assert laptime["着順"].tolist() == list(range(1, 19))
    assert laptime["馬番"].tolist() == _EXPECTED_UMABAN


def test_get_laptime_laps(laptime: pd.DataFrame) -> None:
    """区間ラップを秒で読むこと"""
    assert laptime.loc[0, _LAP_COLUMNS].tolist() == _EXPECTED_FIRST_LAPS
    assert laptime.loc[17, _LAP_COLUMNS].tolist() == _EXPECTED_LAST_LAPS


@pytest.mark.parametrize("rank", sorted(_EXPECTED_TRAILING))
def test_get_laptime_trailing_values(laptime: pd.DataFrame, rank: int) -> None:
    """走破タイム・1000m通過を秒にし、前半3F・上がり・最高速度をそのまま読むこと"""
    row = laptime.loc[laptime["着順"] == rank, JRA_LAPTIME_TRAILING_COLUMNS].iloc[0]
    assert row.tolist() == _EXPECTED_TRAILING[rank]


def test_get_laptime_misread_speed_unit(laptime: pd.DataFrame) -> None:
    """最高速度の単位を読み違えても、読み違えない場合と同じ値になること"""
    scraper, _ = create_scraper_with_mock(load_pdf(FIXTURE_JC_2026))
    with patch("scraping.jra_laptime.RapidOCR", return_value=_AlteredOcr("km/h", "y/y")):
        misread = scraper.get_laptime()
    pd.testing.assert_frame_equal(misread, laptime)


# 準正常系
@pytest.mark.parametrize("status_code", [403, 404])
def test_get_laptime_pdf_not_found(status_code: int) -> None:
    """PDFが403・404の場合にPageNotFoundErrorが発生すること"""
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = status_code
    http_error = requests.exceptions.HTTPError(response=mock_response)
    mock_session.get.return_value.raise_for_status.side_effect = http_error
    scraper = JraLaptimeScraper(2026, 4, "07", 2, 11, session=mock_session)

    with pytest.raises(PageNotFoundError):
        scraper.get_laptime()


def test_get_laptime_broken_image_raises_parse_error() -> None:
    """PDFに埋め込まれた画像が読めない場合にParseErrorが発生すること"""
    scraper, _ = create_scraper_with_mock(load_pdf(FIXTURE_JC_2026))
    broken = MagicMock()
    broken.data = b"not a jpeg"
    with (
        patch("scraping.jra_laptime.PdfReader") as reader,
        pytest.raises(ParseError, match="画像を読めません"),
    ):
        reader.return_value.pages[0].images = [broken]
        scraper.get_laptime()


def test_get_laptime_not_pdf_raises_parse_error() -> None:
    """PDFでない中身の場合にParseErrorが発生すること"""
    scraper, _ = create_scraper_with_mock(b"<html></html>")
    with pytest.raises(ParseError):
        scraper.get_laptime()


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        # 1着の200mの区間ラップを読み違えると、区間ラップの合計が走破タイムと合わない
        ("13.3", "18.3", "走破タイム"),
        # 1着の上がり2Fを読み違えると、最後の2区間の合計と合わない
        ("23.0", "28.0", "上がり2F"),
        # 1着の1000m通過を読み違えると、最初の5区間の合計と合わない
        ("1:00.8", "1:06.8", "1000m通過"),
        # 走破タイムが「分:秒」で読めない
        ("2:22.7", "2.22.7", "分:秒"),
        # 3着の着順を4と読み違えると、同着でないのに着順が飛ぶ
        ("3", "4", "着順"),
    ],
)
def test_get_laptime_misread_raises_parse_error(old: str, new: str, message: str) -> None:
    """読み違えた値があり、値どうしが合わない場合にParseErrorが発生すること"""
    scraper, _ = create_scraper_with_mock(load_pdf(FIXTURE_JC_2026))
    with (
        patch("scraping.jra_laptime.RapidOCR", return_value=_AlteredOcr(old, new)),
        pytest.raises(ParseError, match=message),
    ):
        scraper.get_laptime()


def test_get_laptime_missing_first_lap_raises_parse_error() -> None:
    """1頭の最初の区間ラップを読み落とした場合にParseErrorが発生すること"""
    scraper, _ = create_scraper_with_mock(load_pdf(FIXTURE_JC_2026))
    # 「13.0」は5着と9着の200mの区間ラップ
    with (
        patch("scraping.jra_laptime.RapidOCR", return_value=_AlteredOcr("13.0", None)),
        pytest.raises(ParseError, match="200mの区間ラップ"),
    ):
        scraper.get_laptime()


# 異常系
def test_get_laptime_server_error() -> None:
    """500エラーの場合にNetworkErrorが発生すること"""
    mock_session = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 500
    http_error = requests.exceptions.HTTPError(response=mock_response)
    mock_session.get.return_value.raise_for_status.side_effect = http_error
    scraper = JraLaptimeScraper(2026, 5, "05", 8, 12, session=mock_session)

    with pytest.raises(NetworkError):
        scraper.get_laptime()
