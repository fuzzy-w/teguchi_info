"""
アプリケーション設定ファイル
"""
import os
from pathlib import Path

# ベースディレクトリ
BASE_DIR = Path(__file__).parent

# データベース設定
DATABASE_PATH = BASE_DIR / "data" / "market_data.db"
SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH}"
SQLALCHEMY_TRACK_MODIFICATIONS = False

# データ保存ディレクトリ
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# JPXデータソースURL
JPX_URLS = {
    # 投資部門別売買状況（週次）
    "investor_type": "https://www.jpx.co.jp/markets/statistics-equities/investor-type/index.html",

    # プログラム売買・裁定取引（週次）
    "arbitrage": "https://www.jpx.co.jp/markets/statistics-equities/program/index.html",

    # デリバティブ取引参加者別取引高
    "derivatives_participants": "https://www.jpx.co.jp/markets/derivatives/participant-volume/index.html",
}

# データ収集設定
COLLECTION_CONFIG = {
    # データ取得時のタイムアウト（秒）
    "timeout": 30,

    # リトライ回数
    "max_retries": 3,

    # リトライ間隔（秒）
    "retry_delay": 5,

    # User-Agent
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

# 分析設定
ANALYSIS_CONFIG = {
    # 海外投資家ネット買い越しの閾値（億円）
    "foreign_net_buy_threshold": 1000,

    # 裁定買い残の警戒レベル（兆円）
    "arbitrage_buy_alert_level": 3.0,

    # 移動平均期間（週）
    "moving_average_weeks": 4,

    # シグナル生成の連続週数
    "signal_consecutive_weeks": 2,
}

# Flask設定
class FlaskConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-change-in-production"
    DEBUG = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
    PORT = int(os.environ.get("FLASK_PORT", 5000))

# ログ設定
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
        },
        "file": {
            "class": "logging.FileHandler",
            "filename": str(BASE_DIR / "app.log"),
            "formatter": "default",
        },
    },
    "root": {
        "level": "INFO",
        "handlers": ["console", "file"],
    },
}
