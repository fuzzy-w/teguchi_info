"""
市場シグナル生成モジュール

分析指標に基づいて売買シグナルを生成します。
"""
import sys
from pathlib import Path
from datetime import datetime
import logging
import numpy as np

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config import ANALYSIS_CONFIG, SQLALCHEMY_DATABASE_URI
from src.database.models import get_engine, get_session, MarketSignal
from src.analysis.indicators import MarketIndicators

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def convert_to_native_types(obj):
    """NumPy型をPythonネイティブ型に変換"""
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_to_native_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_native_types(item) for item in obj]
    return obj


class SignalGenerator:
    """シグナル生成クラス"""

    def __init__(self):
        self.engine = get_engine(SQLALCHEMY_DATABASE_URI)
        self.session = get_session(self.engine)
        self.indicators = MarketIndicators()

    def generate_signal(self):
        """
        現在の市場状況に基づいてシグナルを生成

        Returns:
            dict: シグナル情報
        """
        logger.info("シグナルを生成しています...")

        # 複合スコアを計算
        composite = self.indicators.calculate_composite_score()

        if composite["status"] != "success":
            return {
                "signal_type": "neutral",
                "signal_strength": 0,
                "message": "データ不足のためシグナル生成不可",
            }

        score = composite["composite_score"]
        judgment = composite["judgment"]

        # シグナルタイプを決定
        if score >= 5:
            signal_type = "buy"
            signal_strength = min(100, abs(score) * 10)
        elif score >= 2:
            signal_type = "buy"
            signal_strength = min(100, abs(score) * 10)
        elif score <= -5:
            signal_type = "sell"
            signal_strength = min(100, abs(score) * 10)
        elif score <= -2:
            signal_type = "sell"
            signal_strength = min(100, abs(score) * 10)
        else:
            signal_type = "neutral"
            signal_strength = 50

        # 詳細メッセージを生成
        message = self._generate_message(composite)

        signal = {
            "signal_type": signal_type,
            "signal_strength": round(signal_strength, 2),
            "judgment": judgment,
            "composite_score": score,
            "message": message,
            "details": composite,
            "generated_at": datetime.now().isoformat(),
        }

        # データベースに保存
        self._save_signal(signal, composite)

        # NumPy型をPythonネイティブ型に変換してから返す
        return convert_to_native_types(signal)

    def _generate_message(self, composite):
        """
        シグナルの詳細メッセージを生成

        Args:
            composite: 複合スコア分析結果

        Returns:
            str: メッセージ
        """
        foreign = composite["foreign_trend"]
        arbitrage = composite["arbitrage_pressure"]
        judgment = composite["judgment"]

        messages = []

        # 海外投資家の動向
        if foreign["latest_net_position"] > 1000:
            messages.append(f"海外投資家が{foreign['consecutive_weeks']}週連続で大幅買い越し（{foreign['latest_net_position']:.0f}億円）")
        elif foreign["latest_net_position"] > 0:
            messages.append(f"海外投資家が買い越し（{foreign['latest_net_position']:.0f}億円）")
        elif foreign["latest_net_position"] < -1000:
            messages.append(f"海外投資家が{abs(foreign['consecutive_weeks'])}週連続で大幅売り越し（{foreign['latest_net_position']:.0f}億円）")
        elif foreign["latest_net_position"] < 0:
            messages.append(f"海外投資家が売り越し（{foreign['latest_net_position']:.0f}億円）")

        # 裁定残高
        if arbitrage["buy_pressure_level"] == "高":
            messages.append(f"裁定買い残が高水準（{arbitrage['arbitrage_buy_balance']:.2f}兆円）、将来の売り圧力に警戒")
        else:
            messages.append(f"裁定買い残は通常レベル（{arbitrage['arbitrage_buy_balance']:.2f}兆円）")

        # 総合判定
        messages.append(f"→ 総合判定: {judgment}")

        return "。".join(messages) + "。"

    def _save_signal(self, signal, composite):
        """
        シグナルをデータベースに保存

        Args:
            signal: シグナル情報
            composite: 複合分析結果
        """
        try:
            today = datetime.now().date()

            # 今日のシグナルが既に存在するかチェック
            existing = self.session.query(MarketSignal).filter_by(date=today).first()

            foreign = composite.get("foreign_trend", {})
            arbitrage = composite.get("arbitrage_pressure", {})

            if existing:
                # 更新
                existing.signal_type = signal["signal_type"]
                existing.signal_strength = signal["signal_strength"]
                existing.foreign_net_position = foreign.get("latest_net_position")
                existing.arbitrage_buy_balance = arbitrage.get("arbitrage_buy_balance")
                existing.arbitrage_sell_balance = arbitrage.get("arbitrage_sell_balance")
                existing.analysis_message = signal["message"]
                logger.info("既存のシグナルを更新しました")
            else:
                # 新規作成
                new_signal = MarketSignal(
                    date=today,
                    signal_type=signal["signal_type"],
                    signal_strength=signal["signal_strength"],
                    foreign_net_position=foreign.get("latest_net_position"),
                    arbitrage_buy_balance=arbitrage.get("arbitrage_buy_balance"),
                    arbitrage_sell_balance=arbitrage.get("arbitrage_sell_balance"),
                    analysis_message=signal["message"],
                )
                self.session.add(new_signal)
                logger.info("新規シグナルを保存しました")

            self.session.commit()

        except Exception as e:
            self.session.rollback()
            logger.error(f"シグナル保存エラー: {e}")

    def get_recent_signals(self, days=30):
        """
        最近のシグナル履歴を取得

        Args:
            days: 過去何日分を取得するか

        Returns:
            list: シグナルのリスト
        """
        from datetime import timedelta

        cutoff_date = datetime.now().date() - timedelta(days=days)

        signals = self.session.query(MarketSignal).filter(
            MarketSignal.date >= cutoff_date
        ).order_by(MarketSignal.date.desc()).all()

        return [
            {
                "date": str(signal.date),
                "signal_type": signal.signal_type,
                "signal_strength": signal.signal_strength,
                "message": signal.analysis_message,
            }
            for signal in signals
        ]

    def __del__(self):
        """デストラクタ"""
        if hasattr(self, "session"):
            self.session.close()


def main():
    """テスト実行用"""
    generator = SignalGenerator()

    print("\n=== シグナル生成 ===")
    signal = generator.generate_signal()

    print(f"\nシグナルタイプ: {signal['signal_type']}")
    print(f"シグナル強度: {signal['signal_strength']}")
    print(f"判定: {signal['judgment']}")
    print(f"複合スコア: {signal['composite_score']}")
    print(f"\nメッセージ:")
    print(signal['message'])

    print("\n=== 最近のシグナル履歴 ===")
    recent = generator.get_recent_signals(days=7)
    for s in recent:
        print(f"{s['date']}: {s['signal_type']} (強度: {s['signal_strength']})")


if __name__ == "__main__":
    main()
