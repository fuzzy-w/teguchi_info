"""
市場指標計算モジュール

投資部門別データと裁定残高データから各種指標を計算します。
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
import logging

import pandas as pd
import numpy as np

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config import ANALYSIS_CONFIG, SQLALCHEMY_DATABASE_URI
from src.database.models import get_engine, get_session, InvestorTradingData, ArbitrageData

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def to_python_type(value):
    """NumPy/Pandas型をPythonネイティブ型に変換"""
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer, np.int64, np.int32)):
        return int(value)
    if isinstance(value, (np.floating, np.float64, np.float32)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


class MarketIndicators:
    """市場指標計算クラス"""

    def __init__(self):
        self.engine = get_engine(SQLALCHEMY_DATABASE_URI)
        self.session = get_session(self.engine)

    def get_investor_data(self, days=90):
        """
        投資部門別データを取得

        Args:
            days: 過去何日分のデータを取得するか

        Returns:
            pandas.DataFrame
        """
        cutoff_date = datetime.now().date() - timedelta(days=days)

        query = self.session.query(InvestorTradingData).filter(
            InvestorTradingData.date >= cutoff_date
        ).order_by(InvestorTradingData.date)

        df = pd.read_sql(query.statement, self.session.bind)
        return df

    def get_arbitrage_data(self, days=90):
        """
        裁定残高データを取得

        Args:
            days: 過去何日分のデータを取得するか

        Returns:
            pandas.DataFrame
        """
        cutoff_date = datetime.now().date() - timedelta(days=days)

        query = self.session.query(ArbitrageData).filter(
            ArbitrageData.date >= cutoff_date
        ).order_by(ArbitrageData.date)

        df = pd.read_sql(query.statement, self.session.bind)
        return df

    def calculate_foreign_net_position(self, df=None):
        """
        海外投資家のネットポジションを計算

        Args:
            df: 投資部門別データのDataFrame（Noneの場合は自動取得）

        Returns:
            pandas.DataFrame: 日付とネットポジション
        """
        if df is None:
            df = self.get_investor_data()

        if df.empty:
            logger.warning("投資部門別データが空です")
            return pd.DataFrame()

        result = df[["date", "foreign_net_value"]].copy()
        result["net_position_billion"] = result["foreign_net_value"] / 100  # 億円単位に変換

        return result

    def calculate_moving_average(self, df, column, window=4):
        """
        移動平均を計算

        Args:
            df: DataFrame
            column: 対象カラム名
            window: 移動平均の期間（週）

        Returns:
            pandas.Series: 移動平均値
        """
        return df[column].rolling(window=window, min_periods=1).mean()

    def calculate_foreign_trend(self, weeks=12):
        """
        海外投資家の買い越し・売り越しトレンドを分析

        Returns:
            dict: トレンド分析結果
        """
        df = self.get_investor_data(days=weeks * 7)

        if df.empty:
            return {"status": "no_data", "message": "データがありません"}

        # 最新のネットポジション
        latest = df.iloc[-1]
        latest_net = latest["foreign_net_value"] / 100  # 億円

        # 移動平均
        df["ma_4w"] = self.calculate_moving_average(df, "foreign_net_value", window=4)

        # 連続買い越し/売り越し週数をカウント
        consecutive_weeks = self._count_consecutive_weeks(df["foreign_net_value"])

        # トレンド判定
        if latest_net > 0:
            trend = "買い越し"
        elif latest_net < 0:
            trend = "売り越し"
        else:
            trend = "中立"

        return {
            "status": "success",
            "latest_net_position": float(round(latest_net, 2)),
            "trend": trend,
            "consecutive_weeks": to_python_type(consecutive_weeks),
            "moving_average_4w": float(round(df["ma_4w"].iloc[-1] / 100, 2)) if not df.empty else 0,
            "last_update": str(latest["date"]),
        }

    def calculate_arbitrage_pressure(self, weeks=12):
        """
        裁定残高からの需給圧力を分析

        Returns:
            dict: 裁定残高分析結果
        """
        df = self.get_arbitrage_data(days=weeks * 7)

        if df.empty:
            return {"status": "no_data", "message": "データがありません"}

        latest = df.iloc[-1]

        # 裁定買い残（兆円単位）
        buy_balance = latest["arbitrage_buy_value"] / 1_000_000  # 兆円
        sell_balance = latest["arbitrage_sell_value"] / 1_000_000  # 兆円

        # 閾値判定
        alert_level = ANALYSIS_CONFIG["arbitrage_buy_alert_level"]
        buy_pressure = "高" if buy_balance > alert_level else "通常"

        # 前週比
        if len(df) >= 2:
            prev = df.iloc[-2]
            buy_change = buy_balance - (prev["arbitrage_buy_value"] / 1_000_000)
            sell_change = sell_balance - (prev["arbitrage_sell_value"] / 1_000_000)
        else:
            buy_change = 0
            sell_change = 0

        return {
            "status": "success",
            "arbitrage_buy_balance": float(round(buy_balance, 3)),
            "arbitrage_sell_balance": float(round(sell_balance, 3)),
            "buy_pressure_level": buy_pressure,
            "buy_change_from_prev_week": float(round(buy_change, 3)),
            "sell_change_from_prev_week": float(round(sell_change, 3)),
            "last_update": str(latest["date"]),
        }

    def calculate_composite_score(self):
        """
        複合需給スコアを計算

        スコア範囲: -10 (弱気) ~ +10 (強気)

        Returns:
            dict: 総合スコアと内訳
        """
        foreign_trend = self.calculate_foreign_trend()
        arbitrage_pressure = self.calculate_arbitrage_pressure()

        if foreign_trend["status"] != "success" or arbitrage_pressure["status"] != "success":
            return {"status": "error", "message": "データ不足のためスコア計算不可"}

        score = 0
        breakdown = {}

        # 海外投資家スコア (-5 ~ +5)
        foreign_net = foreign_trend["latest_net_position"]
        threshold = ANALYSIS_CONFIG["foreign_net_buy_threshold"]

        if foreign_net > threshold:
            foreign_score = min(5, foreign_net / threshold * 3)
        elif foreign_net < -threshold:
            foreign_score = max(-5, foreign_net / threshold * 3)
        else:
            foreign_score = foreign_net / threshold

        breakdown["foreign_investor_score"] = float(round(foreign_score, 2))
        score += foreign_score

        # 裁定残高スコア (-3 ~ +3)
        buy_balance = arbitrage_pressure["arbitrage_buy_balance"]
        alert_level = ANALYSIS_CONFIG["arbitrage_buy_alert_level"]

        if buy_balance > alert_level:
            # 高水準の買い残 = 将来の売り圧力 = マイナススコア
            arbitrage_score = -3
        elif buy_balance > alert_level * 0.7:
            arbitrage_score = -1
        else:
            arbitrage_score = 1

        breakdown["arbitrage_score"] = int(arbitrage_score)
        score += arbitrage_score

        # 連続性ボーナス (-2 ~ +2)
        consecutive_weeks = foreign_trend["consecutive_weeks"]
        if abs(consecutive_weeks) >= 2:
            consecutive_bonus = min(2, abs(consecutive_weeks) - 1) * np.sign(consecutive_weeks)
        else:
            consecutive_bonus = 0

        breakdown["consecutive_bonus"] = to_python_type(consecutive_bonus)
        score += consecutive_bonus

        # 総合判定
        if score >= 5:
            judgment = "強気"
        elif score >= 2:
            judgment = "やや強気"
        elif score <= -5:
            judgment = "弱気"
        elif score <= -2:
            judgment = "やや弱気"
        else:
            judgment = "中立"

        return {
            "status": "success",
            "composite_score": float(round(score, 2)),
            "judgment": judgment,
            "breakdown": breakdown,
            "foreign_trend": foreign_trend,
            "arbitrage_pressure": arbitrage_pressure,
        }

    def _count_consecutive_weeks(self, series):
        """
        連続した正/負の値の週数をカウント

        Returns:
            int: 連続週数（正の値なら買い越し、負なら売り越し）
        """
        if series.empty or pd.isna(series.iloc[-1]):
            return 0

        latest_sign = np.sign(series.iloc[-1])
        if latest_sign == 0:
            return 0

        count = 0
        for value in reversed(series.values):
            if np.sign(value) == latest_sign:
                count += 1
            else:
                break

        return int(count * latest_sign)

    def __del__(self):
        """デストラクタ：セッションをクローズ"""
        if hasattr(self, "session"):
            self.session.close()


def main():
    """テスト実行用メイン関数"""
    indicators = MarketIndicators()

    print("\n=== 海外投資家トレンド分析 ===")
    foreign_trend = indicators.calculate_foreign_trend()
    print(foreign_trend)

    print("\n=== 裁定残高分析 ===")
    arbitrage = indicators.calculate_arbitrage_pressure()
    print(arbitrage)

    print("\n=== 複合スコア ===")
    composite = indicators.calculate_composite_score()
    print(composite)


if __name__ == "__main__":
    main()
