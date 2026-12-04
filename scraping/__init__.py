"""keiba-scraping: netkeibaおよびJRAから競馬データをスクレイピングするライブラリ

このライブラリは、netkeibaおよびJRAの公式サイトから競馬データを
スクレイピングし、pandas.DataFrameとして取得するためのインターフェースを提供します。
"""

try:
    from importlib.metadata import PackageNotFoundError, version

    __version__ = version("keiba-scraping")
except (PackageNotFoundError, ImportError):
    __version__ = "unknown"

from scraping.config import (
    AFFILIATION_MAP,
    BRACKET_PAYOFF_COLUMNS,
    CORNER_COLUMNS,
    ENTRY_COLUMNS,
    ENTRY_NON_NAN_COLUMNS,
    EXACTA_PAYOFF_COLUMNS,
    GRADE_DICT,
    HORSE_BASIC_INFO_COLUMNS,
    HORSE_INFO_COLUMNS,
    ID_TO_KEIBAJO_DICT,
    JRA_CHOKYO_BATAIJU_COLUMNS,
    JRA_GRADED_RACE_COLUMNS,
    JRA_LAPTIME_LEADING_COLUMNS,
    JRA_LAPTIME_TRAILING_COLUMNS,
    JRA_PRE_RATING_COLUMNS,
    KEIBAJO_TO_ID_DICT,
    LAP_TIME_COLUMNS,
    ODDS_COLUMNS,
    PAST_PERFORMANCES_COLUMNS,
    PAYBACK_COLUMNS,
    QUINELLA_PAYOFF_COLUMNS,
    QUINELLA_PLACE_PAYOFF_COLUMNS,
    RACE_INFO_COLUMNS,
    RACE_LIST_COLUMNS,
    RACE_SCHEDULE_COLUMNS,
    RESULT_COLUMNS,
    SHOW_PAYOFF_COLUMNS,
    THREE_COMBINATION_BETS,
    TRIFECTA_PAYOFF_COLUMNS,
    TRIO_PAYOFF_COLUMNS,
    TWO_COMBINATION_BETS,
    VALID_ENTRY_STATUSES,
    WEIGHT_CONDITIONS,
    WIN_PAYOFF_COLUMNS,
    YOSO_ODDS_COLUMNS,
    ScrapingConfig,
)
from scraping.entry_page import EntryPageScraper
from scraping.exceptions import (
    ChokyoBataijuUnavailableError,
    DriverError,
    ExpectedOddsUnavailableError,
    NetworkError,
    PageNotFoundError,
    ParseError,
    PreRatingUnavailableError,
    ScrapingError,
)
from scraping.horse_info import HorseInfoScraper
from scraping.horse_page import HorsePageScraper
from scraping.jra_chokyo_bataiju import JraChokyoBataijuScraper
from scraping.jra_graded_race import JraGradedRaceScraper
from scraping.jra_pre_rating import JraPreRatingScraper
from scraping.odds import (
    scrape_odds_from_jra,
    scrape_odds_from_netkeiba,
    scrape_yoso_odds_from_netkeiba,
)
from scraping.race_info import scrape_race_info
from scraping.race_list import RaceListScraper
from scraping.race_schedule import RaceScheduleScraper
from scraping.result_page import ResultPageScraper
from scraping.url_builder import (
    build_entry_url,
    build_horse_info_url,
    build_horse_list_url,
    build_jra_g1_weight_url,
    build_jra_graded_race_url,
    build_jra_laptime_url,
    build_jra_pre_rating_url,
    build_odds_api_url,
    build_race_list_url,
    build_result_url,
    build_today_race_list_url,
)
from scraping.utils import (
    calc_interval,
    create_chrome_driver,
    is_race_existence,
    judge_turf_dirt,
    race_id_to_race_info,
    resolve_response_encoding,
    set_chrome_options,
)

__all__ = [
    # config
    "ScrapingConfig",
    "KEIBAJO_TO_ID_DICT",
    "ID_TO_KEIBAJO_DICT",
    "GRADE_DICT",
    "WEIGHT_CONDITIONS",
    "PAYBACK_COLUMNS",
    "TWO_COMBINATION_BETS",
    "THREE_COMBINATION_BETS",
    "RACE_INFO_COLUMNS",
    "ENTRY_COLUMNS",
    "ENTRY_NON_NAN_COLUMNS",
    "VALID_ENTRY_STATUSES",
    "RESULT_COLUMNS",
    "CORNER_COLUMNS",
    "WIN_PAYOFF_COLUMNS",
    "SHOW_PAYOFF_COLUMNS",
    "BRACKET_PAYOFF_COLUMNS",
    "QUINELLA_PAYOFF_COLUMNS",
    "QUINELLA_PLACE_PAYOFF_COLUMNS",
    "EXACTA_PAYOFF_COLUMNS",
    "TRIO_PAYOFF_COLUMNS",
    "TRIFECTA_PAYOFF_COLUMNS",
    "LAP_TIME_COLUMNS",
    "PAST_PERFORMANCES_COLUMNS",
    "HORSE_BASIC_INFO_COLUMNS",
    "HORSE_INFO_COLUMNS",
    "AFFILIATION_MAP",
    "RACE_LIST_COLUMNS",
    "RACE_SCHEDULE_COLUMNS",
    "JRA_GRADED_RACE_COLUMNS",
    "JRA_CHOKYO_BATAIJU_COLUMNS",
    "JRA_LAPTIME_LEADING_COLUMNS",
    "JRA_LAPTIME_TRAILING_COLUMNS",
    "JRA_PRE_RATING_COLUMNS",
    "ODDS_COLUMNS",
    "YOSO_ODDS_COLUMNS",
    # exceptions
    "ScrapingError",
    "PageNotFoundError",
    "ParseError",
    "NetworkError",
    "DriverError",
    "ExpectedOddsUnavailableError",
    "ChokyoBataijuUnavailableError",
    "PreRatingUnavailableError",
    # url_builder
    "build_race_list_url",
    "build_today_race_list_url",
    "build_result_url",
    "build_entry_url",
    "build_horse_info_url",
    "build_horse_list_url",
    "build_jra_graded_race_url",
    "build_jra_g1_weight_url",
    "build_jra_laptime_url",
    "build_jra_pre_rating_url",
    "build_odds_api_url",
    # utils
    "judge_turf_dirt",
    "race_id_to_race_info",
    "calc_interval",
    "set_chrome_options",
    "create_chrome_driver",
    "resolve_response_encoding",
    "is_race_existence",
    # race_info
    "scrape_race_info",
    # entry_page
    "EntryPageScraper",
    # result_page
    "ResultPageScraper",
    # horse_page
    "HorsePageScraper",
    # race_list
    "RaceListScraper",
    # race_schedule
    "RaceScheduleScraper",
    # jra_graded_race
    "JraGradedRaceScraper",
    # jra_chokyo_bataiju
    "JraChokyoBataijuScraper",
    # jra_pre_rating
    "JraPreRatingScraper",
    # horse_info
    "HorseInfoScraper",
    # odds
    "scrape_odds_from_netkeiba",
    "scrape_yoso_odds_from_netkeiba",
    "scrape_odds_from_jra",
]
