"""
APIルート定義
"""
import sys
from pathlib import Path
import logging

from flask import render_template, jsonify, request

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.analysis.indicators import MarketIndicators
from src.analysis.signals import SignalGenerator

logger = logging.getLogger(__name__)


def register_routes(app):
    """全ルートを登録"""

    @app.route("/")
    def index():
        """トップページ"""
        return render_template("index.html")

    @app.route("/api/signal", methods=["GET"])
    def get_signal():
        """現在のシグナルを取得"""
        try:
            generator = SignalGenerator()
            signal = generator.generate_signal()
            return jsonify(signal)
        except Exception as e:
            logger.error(f"シグナル生成エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/foreign-trend", methods=["GET"])
    def get_foreign_trend():
        """海外投資家トレンドを取得"""
        try:
            weeks = request.args.get("weeks", 12, type=int)
            indicators = MarketIndicators()
            trend = indicators.calculate_foreign_trend(weeks=weeks)
            return jsonify(trend)
        except Exception as e:
            logger.error(f"トレンド取得エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/arbitrage", methods=["GET"])
    def get_arbitrage():
        """裁定残高データを取得"""
        try:
            weeks = request.args.get("weeks", 12, type=int)
            indicators = MarketIndicators()
            arbitrage = indicators.calculate_arbitrage_pressure(weeks=weeks)
            return jsonify(arbitrage)
        except Exception as e:
            logger.error(f"裁定データ取得エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/composite-score", methods=["GET"])
    def get_composite_score():
        """複合スコアを取得"""
        try:
            indicators = MarketIndicators()
            composite = indicators.calculate_composite_score()
            return jsonify(composite)
        except Exception as e:
            logger.error(f"複合スコア取得エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/investor-data", methods=["GET"])
    def get_investor_data():
        """投資部門別データ（チャート用）を取得"""
        try:
            days = request.args.get("days", 90, type=int)
            indicators = MarketIndicators()
            df = indicators.get_investor_data(days=days)

            if df.empty:
                return jsonify({"data": []})

            # JSONシリアライズ可能な形式に変換
            data = df[["date", "foreign_net_value", "individual_net_value"]].to_dict(orient="records")

            # 日付を文字列に変換
            for row in data:
                row["date"] = str(row["date"])

            return jsonify({"data": data})
        except Exception as e:
            logger.error(f"投資部門別データ取得エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/arbitrage-data", methods=["GET"])
    def get_arbitrage_data():
        """裁定残高データ（チャート用）を取得"""
        try:
            days = request.args.get("days", 90, type=int)
            indicators = MarketIndicators()
            df = indicators.get_arbitrage_data(days=days)

            if df.empty:
                return jsonify({"data": []})

            data = df[["date", "arbitrage_buy_value", "arbitrage_sell_value"]].to_dict(orient="records")

            for row in data:
                row["date"] = str(row["date"])
                # 兆円単位に変換
                row["arbitrage_buy_trillion"] = row["arbitrage_buy_value"] / 1_000_000
                row["arbitrage_sell_trillion"] = row["arbitrage_sell_value"] / 1_000_000

            return jsonify({"data": data})
        except Exception as e:
            logger.error(f"裁定データ取得エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/signal-history", methods=["GET"])
    def get_signal_history():
        """シグナル履歴を取得"""
        try:
            days = request.args.get("days", 30, type=int)
            generator = SignalGenerator()
            history = generator.get_recent_signals(days=days)
            return jsonify({"signals": history})
        except Exception as e:
            logger.error(f"シグナル履歴取得エラー: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/health", methods=["GET"])
    def health_check():
        """ヘルスチェック"""
        return jsonify({"status": "healthy"})
