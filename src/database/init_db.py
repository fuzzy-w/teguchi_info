"""
データベース初期化スクリプト
"""
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config import SQLALCHEMY_DATABASE_URI, DATA_DIR
from src.database.models import get_engine, create_tables


def init_database():
    """データベースを初期化"""
    print("データベースを初期化しています...")

    # データディレクトリが存在することを確認
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # エンジンを作成
    engine = get_engine(SQLALCHEMY_DATABASE_URI)

    # テーブルを作成
    create_tables(engine)

    print(f"✓ データベースが作成されました: {SQLALCHEMY_DATABASE_URI}")
    print("✓ 以下のテーブルが作成されました:")
    print("  - investor_trading_data (投資部門別売買状況)")
    print("  - arbitrage_data (裁定取引残高)")
    print("  - derivatives_participant_data (デリバティブ取引参加者)")
    print("  - market_signals (市場シグナル)")


if __name__ == "__main__":
    init_database()
