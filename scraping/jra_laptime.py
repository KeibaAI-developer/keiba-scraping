"""JRA各馬ラップタイムスクレイパーモジュール

JRA公式サイトの「各馬ラップタイムデータ」のPDFから、各馬の区間ラップ・走破タイム・上がり・
最高速度を読み取る。PDFは文字データを持たない画像なので、RapidOCRで読み取る。

このモジュールは optional dependencies の ``ocr`` を必要とする。
"""

import io
import logging
import re
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests
from PIL import Image, ImageOps
from pypdf import PdfReader
from rapidocr_onnxruntime import RapidOCR

from scraping.config import (
    JRA_LAPTIME_LEADING_COLUMNS,
    JRA_LAPTIME_TRAILING_COLUMNS,
    ScrapingConfig,
)
from scraping.exceptions import NetworkError, PageNotFoundError, ParseError
from scraping.url_builder import build_jra_laptime_url

# 区間ラップの列の見出し（例: 「200m」）
_LAP_HEADER_PATTERN = re.compile(r"^(\d+)m$")
# 区間ラップ・前半3F・上がり・最高速度の値（例: 「11.8」）
_DECIMAL_PATTERN = re.compile(r"^\d+\.\d$")
# 走破タイム・1000m通過の値（例: 「2:22.7」「0:59.9」）
_TIME_PATTERN = re.compile(r"^(\d+):(\d{2}\.\d)$")
# 着順・馬番の値
_INTEGER_PATTERN = re.compile(r"^\d+$")
# 馬番の列の見出しに含まれる文字
_UMABAN_HEADER_MARK = "番"
# 走破タイム・前半3F・1000m通過・上がり4F・上がり3F・上がり2F・前半最高速度・後半最高速度のうち、
# 「分:秒」で書かれる列
_TIME_COLUMNS = frozenset({"走破タイム", "1000m通過"})
# 前半3F・1000m通過・上がりの区間の長さ（m）
_FIRST_3F_DISTANCE = 600
_FIRST_1000M_DISTANCE = 1000
_LAST_DISTANCES = {"上がり4F": 800, "上がり3F": 600, "上がり2F": 400}
# 着順・馬番のセルの幅の、区間ラップの列の間隔に対する割合の半分
_ID_CELL_HALF_WIDTH_RATIO = 0.22
# 着順・馬番のセルを読み直すときの、余白の幅（px）と拡大率
_ID_CELL_PADDING = 20
_ID_CELL_SCALE = 2
# 地との差を文字の濃さにするときの倍率
_ID_CELL_CONTRAST_GAIN = 3
# 地の色を測る、セルの左右の端の幅（px）
_ID_CELL_BACKGROUND_EDGE = 4
# セルを1つだけ読むと、この表の字体の「1」は「T」などと読まれることがあるため「1」に直す
_ONE_LOOKALIKES = str.maketrans({"T": "1", "I": "1", "l": "1", "|": "1"})


@dataclass(frozen=True)
class _Box:
    """OCRで読み取った文字列1つと、その範囲。

    Attributes:
        x0 (float): 左端の座標
        y0 (float): 上端の座標
        x1 (float): 右端の座標
        y1 (float): 下端の座標
        text (str): 読み取った文字列
    """

    x0: float
    y0: float
    x1: float
    y1: float
    text: str

    @property
    def cx(self) -> float:
        """横の中心の座標"""
        return (self.x0 + self.x1) / 2

    @property
    def cy(self) -> float:
        """縦の中心の座標"""
        return (self.y0 + self.y1) / 2


@dataclass(frozen=True)
class _Grid:
    """各馬の表の列と行の位置。

    Attributes:
        lap_headers (list[_Box]): 区間ラップの列の見出し（左から順）
        rank_cx (float): 着順の列の横の中心の座標
        umaban_cx (float): 馬番の列の横の中心の座標
        row_cys (list[float]): 各馬の行の縦の中心の座標（上から順）
        row_half_height (float): 行の高さの半分
    """

    lap_headers: list[_Box]
    rank_cx: float
    umaban_cx: float
    row_cys: list[float]
    row_half_height: float

    @property
    def lap_pitch(self) -> float:
        """区間ラップの列の間隔"""
        return statistics.median(
            b.cx - a.cx for a, b in zip(self.lap_headers, self.lap_headers[1:])
        )


class JraLaptimeScraper:
    """JRA各馬ラップタイムスクレイパークラス

    Attributes:
        year (int): 開催年
        kai (int): 開催回
        keibajo_code (str): 競馬場コード（"01"〜"10"）
        nichime (int): 開催日目
        race_num (int): レース番号
        config (ScrapingConfig): スクレイピング設定
        session (requests.Session): HTTPセッション
    """

    def __init__(
        self,
        year: int,
        kai: int,
        keibajo_code: str,
        nichime: int,
        race_num: int,
        session: requests.Session | None = None,
        config: ScrapingConfig | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        """初期化

        Args:
            year (int): 開催年
            kai (int): 開催回
            keibajo_code (str): 競馬場コード（"01"〜"10"）
            nichime (int): 開催日目
            race_num (int): レース番号
            session (requests.Session | None): HTTPセッション。省略時は新規作成
            config (ScrapingConfig | None): 設定オブジェクト
            logger (logging.Logger | None): ロガーインスタンス
        """
        self.year = year
        self.kai = kai
        self.keibajo_code = keibajo_code
        self.nichime = nichime
        self.race_num = race_num
        self._logger = logger or logging.getLogger(__name__)
        self.config = config or ScrapingConfig()
        self.session: requests.Session = session or requests.Session()

    def get_laptime(self) -> pd.DataFrame:
        """各馬のラップタイムを取得する

        Returns:
            pd.DataFrame: JRA_LAPTIME_LEADING_COLUMNS、区間ラップの列（「200m」など）、
                JRA_LAPTIME_TRAILING_COLUMNS の順の列を持つ、着順の順の DataFrame

        Raises:
            ValueError: keibajo_code が中央10場のコードでない場合
            NetworkError: PDFの取得に失敗した場合
            PageNotFoundError: PDFが見つからない場合
            ParseError: PDFの読み取りに失敗した場合
        """
        url = build_jra_laptime_url(
            self.year, self.kai, self.keibajo_code, self.nichime, self.race_num, self.config
        )
        content = self._fetch_pdf(url)
        try:
            return _parse_pdf(content)
        except ParseError as exc:
            self._logger.error("各馬ラップタイムのPDFの読み取りに失敗しました: %s (%s)", exc, url)
            raise

    def save_to_csv(self, df: pd.DataFrame, filepath: str) -> None:
        """DataFrameをCSVファイルに保存する

        Args:
            df (pd.DataFrame): 保存するDataFrame
            filepath (str): 保存先ファイルパス
        """
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        self._logger.info("CSVファイルを保存しました: %s", filepath)

    def _fetch_pdf(self, url: str) -> bytes:
        """PDFを取得する

        JRAは公開前や存在しないファイルに403を返すため、403も404と同じく見つからないものとして扱う。

        Args:
            url (str): PDFのURL

        Returns:
            bytes: PDFの中身

        Raises:
            NetworkError: PDFの取得に失敗した場合
            PageNotFoundError: PDFが見つからない場合
        """
        try:
            response = self.session.get(
                url, headers=self.config.headers, timeout=self.config.request_timeout
            )
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else None
            if status_code in (403, 404):
                self._logger.error("各馬ラップタイムのPDFが見つかりません: %s", url)
                raise PageNotFoundError(f"各馬ラップタイムのPDFが見つかりません: {url}") from exc
            self._logger.error("HTTPエラーが発生しました: %s", exc)
            raise NetworkError(f"HTTPエラーが発生しました: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            self._logger.error("ネットワークエラーが発生しました: %s", exc)
            raise NetworkError(f"ネットワークエラーが発生しました: {exc}") from exc
        return bytes(response.content)


def _parse_pdf(content: bytes) -> pd.DataFrame:
    """PDFの1ページ目の各馬の表を読み取る

    Args:
        content (bytes): PDFの中身

    Returns:
        pd.DataFrame: 各馬のラップタイムの表（列は get_laptime() と同じ）

    Raises:
        ParseError: 画像が取り出せない場合、表が見つからない場合、読み取った値が合わない場合
    """
    image = _extract_page_image(content)
    engine = RapidOCR()
    boxes = _detect(engine, image)
    grid = _find_grid(boxes)
    records = [_read_row(engine, image, boxes, grid, cy) for cy in grid.row_cys]
    lap_columns = [header.text for header in grid.lap_headers]
    df = pd.DataFrame(
        records, columns=JRA_LAPTIME_LEADING_COLUMNS + lap_columns + JRA_LAPTIME_TRAILING_COLUMNS
    )
    _validate(df, lap_columns)
    return df


def _extract_page_image(content: bytes) -> Image.Image:
    """PDFの1ページ目に埋め込まれた画像を取り出す

    Args:
        content (bytes): PDFの中身

    Returns:
        Image.Image: 1ページ目の画像（RGB）

    Raises:
        ParseError: PDFが読めない場合、1ページ目の画像が1枚でない場合、画像が読めない場合
    """
    try:
        page = PdfReader(io.BytesIO(content)).pages[0]
        images = list(page.images)
    except Exception as exc:
        raise ParseError(f"PDFを読めません: {exc}") from exc
    if len(images) != 1:
        raise ParseError(f"1ページ目の画像が1枚ではありません: {len(images)}枚")
    try:
        return Image.open(io.BytesIO(images[0].data)).convert("RGB")
    except OSError as exc:
        raise ParseError(f"1ページ目の画像を読めません: {exc}") from exc


def _detect(engine: RapidOCR, image: Image.Image) -> list[_Box]:
    """画像の文字列をすべて読み取る

    Args:
        engine (RapidOCR): OCRエンジン
        image (Image.Image): 読み取る画像

    Returns:
        list[_Box]: OCRが区切った文字列ごとの、前後の空白を除いた文字列と、画像の左上を原点とする
            画素単位の範囲
    """
    result, _ = engine(np.array(image))
    boxes: list[_Box] = []
    for points, text, _score in result or []:
        xs = [float(point[0]) for point in points]
        ys = [float(point[1]) for point in points]
        boxes.append(_Box(min(xs), min(ys), max(xs), max(ys), str(text).strip()))
    return boxes


def _find_grid(boxes: Sequence[_Box]) -> _Grid:
    """区間ラップの見出しと馬番の見出しから、表の列と行の位置を決める

    区間ラップの見出し（「200m」など）は、各馬の表とその下のハロンタイムの両方にある。
    上にある方を各馬の表の見出しとし、下にある方を各馬の表の下端とする。
    各馬の行は、区間ラップの列にある値を縦の位置が重なるものごとにまとめて決める。区間ラップを
    すべて読み落とした行が無いように、走破タイム・1000m通過（「分:秒」の値）がすべてどれかの行に
    入ることも確かめる。
    着順の列は、馬番の列より左にある整数の位置で決める。

    Args:
        boxes (Sequence[_Box]): ページ全体の読み取り結果

    Returns:
        _Grid: 各馬の表の列と行の位置

    Raises:
        ParseError: 見出しや行が見つからない場合
    """
    header_rows = _group_rows([b for b in boxes if _LAP_HEADER_PATTERN.match(b.text)])
    header_rows = [row for row in header_rows if len(row) > 1]
    if not header_rows:
        raise ParseError("区間ラップの列の見出しが見つかりません")
    lap_headers = sorted(header_rows[0], key=lambda b: b.cx)
    distances = [_lap_distance(header) for header in lap_headers]
    if distances != sorted(set(distances)):
        raise ParseError(f"区間ラップの列の見出しの距離が増えていません: {distances}")
    top = max(b.y1 for b in lap_headers)
    bottom = min(b.y0 for b in header_rows[1]) if len(header_rows) > 1 else float("inf")

    first = lap_headers[0]
    pitch = statistics.median(b.cx - a.cx for a, b in zip(lap_headers, lap_headers[1:]))
    lap_values = [
        b
        for b in boxes
        if top < b.cy < bottom
        and first.cx - pitch / 2 < b.cx < lap_headers[-1].cx + pitch / 2
        and _DECIMAL_PATTERN.match(b.text)
    ]
    row_cys = [statistics.median(b.cy for b in row) for row in _group_rows(lap_values)]
    if len(row_cys) < 2:
        raise ParseError(f"各馬の行が2行以上見つかりません: {len(row_cys)}行")
    row_half_height = statistics.median(b - a for a, b in zip(row_cys, row_cys[1:])) / 2
    orphan_times = [
        b.text
        for b in boxes
        if top < b.cy < bottom
        and _TIME_PATTERN.match(b.text)
        and all(abs(b.cy - cy) >= row_half_height for cy in row_cys)
    ]
    if orphan_times:
        raise ParseError(f"区間ラップを読み落とした行があります: {orphan_times}")

    umaban_headers = [
        b
        for b in boxes
        if _UMABAN_HEADER_MARK in b.text and b.cx < first.x0 and b.y1 <= top + row_half_height
    ]
    if len(umaban_headers) != 1:
        raise ParseError(f"馬番の列の見出しが1つではありません: {len(umaban_headers)}個")
    umaban_cx = umaban_headers[0].cx
    umaban_left = umaban_cx - pitch * _ID_CELL_HALF_WIDTH_RATIO
    rank_cxs = [
        b.cx
        for b in boxes
        if b.x1 < umaban_left
        and _INTEGER_PATTERN.match(b.text)
        and row_cys[0] - row_half_height < b.cy < row_cys[-1] + row_half_height
    ]
    if not rank_cxs:
        raise ParseError("着順の列が見つかりません")
    return _Grid(lap_headers, statistics.median(rank_cxs), umaban_cx, row_cys, row_half_height)


def _group_rows(boxes: Sequence[_Box]) -> list[list[_Box]]:
    """文字列を縦の位置が重なるものごとにまとめ、上から順に返す

    Args:
        boxes (Sequence[_Box]): まとめる文字列

    Returns:
        list[list[_Box]]: 縦の位置が重なる文字列のまとまり（上から順）
    """
    rows: list[list[_Box]] = []
    for box in sorted(boxes, key=lambda b: b.cy):
        if rows and box.y0 < rows[-1][-1].y1 and box.cy > rows[-1][-1].y0:
            rows[-1].append(box)
        else:
            rows.append([box])
    return rows


def _lap_distance(header: _Box) -> int:
    """区間ラップの列の見出しの距離（m）

    Args:
        header (_Box): 区間ラップの列の見出し

    Returns:
        int: 見出しの距離（「200m」なら200）

    Raises:
        ParseError: 区間ラップの列の見出しでない場合
    """
    match = _LAP_HEADER_PATTERN.match(header.text)
    if match is None:
        raise ParseError(f"区間ラップの列の見出しではありません: {header.text!r}")
    return int(match.group(1))


def _read_row(
    engine: RapidOCR,
    image: Image.Image,
    boxes: Sequence[_Box],
    grid: _Grid,
    cy: float,
) -> list[object]:
    """1頭分の行を読み取る

    Args:
        engine (RapidOCR): OCRエンジン（着順・馬番のセルを読み直すときに使う）
        image (Image.Image): ページの画像
        boxes (Sequence[_Box]): ページ全体の読み取り結果
        grid (_Grid): 各馬の表の列と行の位置
        cy (float): 行の縦の中心の座標

    Returns:
        list[object]: 着順、馬番、区間ラップ（左の列から順）、JRA_LAPTIME_TRAILING_COLUMNS の順の
            値。走破タイムと1000m通過は秒にした値

    Raises:
        ParseError: 値が読み取れない場合
    """
    in_row = [b for b in boxes if abs(b.cy - cy) < grid.row_half_height and b.text]
    row_boxes = [b for b in in_row if not _is_unit(b, in_row)]
    last = grid.lap_headers[-1]
    half_pitch = grid.lap_pitch / 2
    rank = _read_integer(engine, image, row_boxes, grid, grid.rank_cx, cy)
    umaban = _read_integer(engine, image, row_boxes, grid, grid.umaban_cx, cy)

    laps: list[float] = []
    for header in grid.lap_headers:
        cells = [b for b in row_boxes if abs(b.cx - header.cx) < half_pitch]
        if len(cells) != 1:
            raise ParseError(
                f"{rank}着の{header.text}の区間ラップが1つではありません: {[b.text for b in cells]}"
            )
        laps.append(_parse_decimal(cells[0].text))

    trailing_boxes = sorted(
        (b for b in row_boxes if b.cx > last.cx + half_pitch),
        key=lambda b: b.cx,
    )
    if len(trailing_boxes) != len(JRA_LAPTIME_TRAILING_COLUMNS):
        raise ParseError(
            f"{rank}着の走破タイム以降の値の数が{len(JRA_LAPTIME_TRAILING_COLUMNS)}個では"
            f"ありません: {[b.text for b in trailing_boxes]}"
        )
    trailing = [
        _parse_time(box.text) if column in _TIME_COLUMNS else _parse_decimal(box.text)
        for column, box in zip(JRA_LAPTIME_TRAILING_COLUMNS, trailing_boxes, strict=True)
    ]
    return [rank, umaban, *laps, *trailing]


def _is_unit(box: _Box, row_boxes: Sequence[_Box]) -> bool:
    """最高速度の値の下に添えられた単位（「km/h」）かどうか

    単位はOCRが「y/y」などと読み違えることがあるため、文字列ではなく位置で見分ける。
    同じ行で横の範囲が重なり、縦の中心が上にある文字列があれば単位とする。

    Args:
        box (_Box): 見分ける文字列
        row_boxes (Sequence[_Box]): 同じ行の文字列

    Returns:
        bool: 単位なら True
    """
    return any(other.x0 < box.x1 and box.x0 < other.x1 and other.cy < box.cy for other in row_boxes)


def _read_integer(
    engine: RapidOCR,
    image: Image.Image,
    row_boxes: Sequence[_Box],
    grid: _Grid,
    cx: float,
    cy: float,
) -> int:
    """着順・馬番のセルの整数を読み取る

    ページ全体の読み取りでセルに整数が1つだけあれば、その値にする。無ければセルを切り出して
    読み直す（ページ全体の読み取りでは、色の付いた枠の白抜きの数字や「1」を読み落とすことがある）。

    Args:
        engine (RapidOCR): OCRエンジン
        image (Image.Image): ページの画像
        row_boxes (Sequence[_Box]): 行の中の読み取り結果
        grid (_Grid): 各馬の表の列と行の位置
        cx (float): セルの横の中心の座標
        cy (float): セルの縦の中心の座標

    Returns:
        int: セルの整数

    Raises:
        ParseError: 整数が読み取れない場合
    """
    half_width = grid.lap_pitch * _ID_CELL_HALF_WIDTH_RATIO
    found = [b for b in row_boxes if abs(b.cx - cx) < half_width and _INTEGER_PATTERN.match(b.text)]
    if len(found) == 1:
        return int(found[0].text)
    return _read_cell_integer(engine, image, grid, cx, cy)


def _read_cell_integer(
    engine: RapidOCR, image: Image.Image, grid: _Grid, cx: float, cy: float
) -> int:
    """着順・馬番のセルを切り出して読み取る

    馬番は枠の色（白・黒・赤・青・黄・緑・橙・桃）の上に書かれ、白抜きの数字もある。
    セルの左右の端の色を地の色とし、地との差の大きさで文字を黒、地を白にしてから読む。

    Args:
        engine (RapidOCR): OCRエンジン
        image (Image.Image): ページの画像
        grid (_Grid): 各馬の表の列と行の位置
        cx (float): セルの横の中心の座標
        cy (float): セルの縦の中心の座標

    Returns:
        int: セルの整数

    Raises:
        ParseError: 整数が読み取れない場合
    """
    half_width = grid.lap_pitch * _ID_CELL_HALF_WIDTH_RATIO
    cell = image.crop(
        (
            round(cx - half_width),
            round(cy - grid.row_half_height),
            round(cx + half_width),
            round(cy + grid.row_half_height),
        )
    )
    gray = np.asarray(cell.convert("L"), dtype=float)
    edge = _ID_CELL_BACKGROUND_EDGE
    background = float(np.median(np.concatenate([gray[:, :edge].ravel(), gray[:, -edge:].ravel()])))
    ink = np.clip(np.abs(gray - background) * _ID_CELL_CONTRAST_GAIN, 0, 255)
    normalized = Image.fromarray((255 - ink).astype(np.uint8)).convert("RGB")
    normalized = ImageOps.expand(normalized, _ID_CELL_PADDING, fill=(255, 255, 255))
    normalized = normalized.resize(
        (normalized.width * _ID_CELL_SCALE, normalized.height * _ID_CELL_SCALE)
    )
    texts = [box.text.translate(_ONE_LOOKALIKES) for box in _detect(engine, normalized)]
    if len(texts) != 1 or not _INTEGER_PATTERN.match(texts[0]):
        raise ParseError(f"着順・馬番を読み取れません: {texts}")
    return int(texts[0])


def _parse_decimal(text: str) -> float:
    """「11.8」のような値を読む

    Args:
        text (str): 読み取った文字列

    Returns:
        float: 値

    Raises:
        ParseError: 小数第1位までの値でない場合
    """
    if not _DECIMAL_PATTERN.match(text):
        raise ParseError(f"小数第1位までの値ではありません: {text!r}")
    return float(text)


def _parse_time(text: str) -> float:
    """「2:22.7」のようなタイムを秒にする

    Args:
        text (str): 読み取った文字列

    Returns:
        float: 秒（小数第1位まで）

    Raises:
        ParseError: 「分:秒」のタイムでない場合
    """
    match = _TIME_PATTERN.match(text)
    if match is None:
        raise ParseError(f"「分:秒」のタイムではありません: {text!r}")
    return round(int(match.group(1)) * 60 + float(match.group(2)), 1)


def _validate(df: pd.DataFrame, lap_columns: list[str]) -> None:
    """読み取った値どうしの関係を確かめる

    区間ラップの合計が、走破タイム・前半3F・1000m通過・上がり4F・上がり3F・上がり2Fと
    小数第1位まで一致することを確かめる。前半3F・1000m通過・上がりは、600m・1000m・上がりの
    起点が区間の境目にある場合だけ比べる（200mで割り切れない距離では、区間の途中になることがある）。

    Args:
        df (pd.DataFrame): 読み取った各馬のラップタイムの表
        lap_columns (list[str]): 区間ラップの列名（左から順）

    Raises:
        ParseError: 着順・馬番の並びがおかしい場合と、値どうしが合わない場合
    """
    ranks = df["着順"].tolist()
    # 同着は同じ着順が続き、その次は同着の頭数だけ飛ぶ（1, 2, 2, 4）
    expected_ranks = [
        rank if index > 0 and rank == ranks[index - 1] else index + 1
        for index, rank in enumerate(ranks)
    ]
    if ranks != expected_ranks:
        raise ParseError(f"着順が1から順に並んでいません: {ranks}")
    umaban = df["馬番"].tolist()
    if len(set(umaban)) != len(umaban) or not all(1 <= n <= 18 for n in umaban):
        raise ParseError(f"馬番が1〜18の重複しない値ではありません: {umaban}")

    distances = [int(column.removesuffix("m")) for column in lap_columns]
    total = distances[-1]
    boundaries = {0, *distances}
    spans = {"走破タイム": lap_columns}
    for column, end in (("前半3F", _FIRST_3F_DISTANCE), ("1000m通過", _FIRST_1000M_DISTANCE)):
        if end in boundaries:
            spans[column] = [c for c, d in zip(lap_columns, distances) if d <= end]
    for column, length in _LAST_DISTANCES.items():
        if total - length in boundaries:
            spans[column] = [c for c, d in zip(lap_columns, distances) if d > total - length]
    for _, row in df.iterrows():
        for column, laps in spans.items():
            lap_sum = sum(round(float(row[lap]) * 10) for lap in laps)
            if lap_sum != round(float(row[column]) * 10):
                raise ParseError(
                    f"{row['着順']}着の{column}（{row[column]}）が区間ラップの合計"
                    f"（{lap_sum / 10}）と合いません"
                )
