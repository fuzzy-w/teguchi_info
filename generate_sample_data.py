"""
サンプルデータ生成スクリプト（テスト用）
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
import random

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import SQLALCHEMY_DATABASE_URI
from src.database.models import (
    get_engine, get_session,
    InvestorTradingData, ArbitrageData
)


def generate_sample_data():
    """サンプルデータを生成してDBに保存"""
    engine = get_engine(SQLALCHEMY_DATABASE_URI)
    session = get_session(engine)

    print("サンプルデータを生成中...")

    # 過去12週間のデータを生成
    base_date = datetime.now().date()
    weeks = 12

    for i in range(weeks):
        # 日付（毎週金曜日を想定）
        date = base_date - timedelta(weeks=weeks-i-1)

        # 投資部門別売買データ
        # トレンド: 最初は売り越し、後半は買い越しに転換
        trend_factor = (i - weeks/2) / weeks
        foreign_net = random.uniform(800, 1500) * trend_factor + random.uniform(-300, 300)

        investor_data = InvestorTradingData(
            date=date,
            foreign_buy_value=random.uniform(200000, 350000),  # 百万円
            foreign_sell_value=random.uniform(200000, 350000) - foreign_net * 100,
            foreign_net_value=foreign_net * 100,
            individual_buy_value=random.uniform(150000, 250000),
            individual_sell_value=random.uniform(150000, 250000),
            individual_net_value=random.uniform(-5000, 5000),
            trust_buy_value=random.uniform(100000, 150000),
            trust_sell_value=random.uniform(100000, 150000),
            trust_net_value=random.uniform(-3000, 3000),
        )

        # 裁定取引データ
        # 裁定買い残: 徐々に増加傾向
        arb_buy = 2.5 + (i / weeks) * 0.8 + random.uniform(-0.1, 0.1)  # 兆円
        arb_sell = 0.3 + random.uniform(-0.05, 0.05)  # 兆円

        arbitrage_data = ArbitrageData(
            date=date,
            arbitrage_buy_value=arb_buy * 1_000_000,  # 百万円に変換
            arbitrage_buy_volume=random.uniform(400000, 600000),  # 千株
            arbitrage_sell_value=arb_sell * 1_000_000,
            arbitrage_sell_volume=random.uniform(50000, 80000),
            arbitrage_net_value=(arb_buy - arb_sell) * 1_000_000,
            arbitrage_net_volume=random.uniform(350000, 520000),
        )

        session.add(investor_data)
        session.add(arbitrage_data)

    try:
        session.commit()
        print(f"✓ {weeks}週間分のサンプルデータを生成しました")
        print(f"  - 投資部門別データ: {weeks}件")
        print(f"  - 裁定取引データ: {weeks}件")

        # データを確認
        print("\n最新データのサンプル:")
        latest_investor = session.query(InvestorTradingData).order_by(
            InvestorTradingData.date.desc()
        ).first()
        latest_arb = session.query(ArbitrageData).order_by(
            ArbitrageData.date.desc()
        ).first()

        print(f"  投資部門別（{latest_investor.date}）:")
        print(f"    海外投資家ネット: {latest_investor.foreign_net_value/100:.0f}億円")

        print(f"  裁定残高（{latest_arb.date}）:")
        print(f"    裁定買い残: {latest_arb.arbitrage_buy_value/1_000_000:.2f}兆円")

    except Exception as e:
        session.rollback()
        print(f"エラー: {e}")
    finally:
        session.close()


if __name__ == "__main__":
    generate_sample_data()
