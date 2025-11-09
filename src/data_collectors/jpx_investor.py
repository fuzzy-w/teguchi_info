"""
JPX投資部門別売買状況データ取得モジュール

JPX公式サイトから投資部門別（海外投資家、個人投資家等）の売買データを取得し、
データベースに保存します。
"""
import sys
from pathlib import Path
from datetime import datetime, timedelta
import time
import logging

import requests
from bs4 import BeautifulSoup
import pandas as pd

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config import JPX_URLS, COLLECTION_CONFIG, DATA_DIR, SQLALCHEMY_DATABASE_URI
from src.database.models import get_engine, get_session, InvestorTradingData

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JPXInvestorDataCollector:
    """JPX投資部門別売買データ収集クラス"""

    def __init__(self):
        self.base_url = JPX_URLS["investor_type"]
        self.timeout = COLLECTION_CONFIG["timeout"]
        self.max_retries = COLLECTION_CONFIG["max_retries"]
        self.retry_delay = COLLECTION_CONFIG["retry_delay"]
        self.headers = {"User-Agent": COLLECTION_CONFIG["user_agent"]}
        self.engine = get_engine(SQLALCHEMY_DATABASE_URI)

    def fetch_csv_url(self):
        """
        JPXサイトから投資部門別データのCSVファイルURLを取得

        注: 実際のJPXサイト構造に応じて、このメソッドは調整が必要です。
        現在は、サンプル実装として週次CSVファイルのURL検索ロジックを示しています。
        """
        logger.info(f"JPXサイトにアクセスしています: {self.base_url}")

        try:
            response = requests.get(self.base_url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, "html.parser")

            # CSVファイルへのリンクを検索
            # JPXサイトでは通常 "週間" または "weekly" を含むリンク
            csv_links = []
            for link in soup.find_all("a", href=True):
                href = link["href"]
                # CSV形式のファイルを探す
                if ".csv" in href.lower() or "csv" in link.text.lower():
                    if href.startswith("/"):
                        href = f"https://www.jpx.co.jp{href}"
                    elif not href.startswith("http"):
                        href = f"https://www.jpx.co.jp/markets/statistics-equities/investor-type/{href}"
                    csv_links.append(href)

            if csv_links:
                logger.info(f"CSVリンクを発見: {csv_links[0]}")
                return csv_links[0]
            else:
                logger.warning("CSVリンクが見つかりませんでした")
                return None

        except Exception as e:
            logger.error(f"CSVリンク取得エラー: {e}")
            return None

    def download_csv(self, csv_url):
        """CSVファイルをダウンロード"""
        logger.info(f"CSVファイルをダウンロード: {csv_url}")

        for attempt in range(self.max_retries):
            try:
                response = requests.get(csv_url, headers=self.headers, timeout=self.timeout)
                response.raise_for_status()

                # CSVファイルを保存
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = DATA_DIR / f"investor_data_{timestamp}.csv"

                with open(file_path, "wb") as f:
                    f.write(response.content)

                logger.info(f"CSVファイルを保存: {file_path}")
                return file_path

            except Exception as e:
                logger.warning(f"ダウンロード試行 {attempt + 1}/{self.max_retries} 失敗: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    logger.error("CSVダウンロードに失敗しました")
                    return None

    def parse_csv(self, file_path):
        """
        CSVファイルをパースしてDataFrameに変換

        注: JPXのCSVフォーマットに応じて調整が必要です。
        ここではサンプルのパース処理を示しています。
        """
        logger.info(f"CSVファイルをパース: {file_path}")

        try:
            # CSVを読み込み（エンコーディングはJPXサイトに応じて調整）
            # 通常はShift-JISまたはUTF-8
            try:
                df = pd.read_csv(file_path, encoding="shift-jis")
            except:
                df = pd.read_csv(file_path, encoding="utf-8")

            logger.info(f"データ行数: {len(df)}")
            logger.info(f"カラム: {df.columns.tolist()}")

            return df

        except Exception as e:
            logger.error(f"CSVパースエラー: {e}")
            return None

    def save_to_database(self, df):
        """
        DataFrameのデータをデータベースに保存

        注: 実際のCSV構造に応じてカラムマッピングを調整してください
        """
        logger.info("データベースに保存中...")

        session = get_session(self.engine)
        saved_count = 0

        try:
            # CSVの各行を処理（実際の列名に応じて調整が必要）
            for _, row in df.iterrows():
                # サンプル: 日付と海外投資家データを抽出
                # 実際のCSV構造に応じて変更してください
                try:
                    # 日付パース（フォーマットに応じて調整）
                    date_str = str(row.get("日付", row.get("Date", "")))
                    if not date_str:
                        continue

                    trade_date = pd.to_datetime(date_str).date()

                    # 既存データをチェック
                    existing = session.query(InvestorTradingData).filter_by(date=trade_date).first()

                    if existing:
                        logger.debug(f"データが既に存在: {trade_date}")
                        continue

                    # 新規データ作成
                    data = InvestorTradingData(
                        date=trade_date,
                        # 実際のカラム名に合わせて調整
                        foreign_buy_value=self._parse_float(row.get("海外投資家_買い", 0)),
                        foreign_sell_value=self._parse_float(row.get("海外投資家_売り", 0)),
                        foreign_net_value=self._parse_float(row.get("海外投資家_差引", 0)),
                        individual_buy_value=self._parse_float(row.get("個人_買い", 0)),
                        individual_sell_value=self._parse_float(row.get("個人_売り", 0)),
                        individual_net_value=self._parse_float(row.get("個人_差引", 0)),
                    )

                    session.add(data)
                    saved_count += 1

                except Exception as e:
                    logger.warning(f"行のパースエラー: {e}")
                    continue

            session.commit()
            logger.info(f"✓ {saved_count}件のデータを保存しました")

        except Exception as e:
            session.rollback()
            logger.error(f"データベース保存エラー: {e}")
        finally:
            session.close()

    def _parse_float(self, value):
        """文字列を浮動小数点数に変換"""
        try:
            if pd.isna(value):
                return None
            # カンマを除去して数値に変換
            return float(str(value).replace(",", ""))
        except:
            return None

    def run(self):
        """データ収集の全プロセスを実行"""
        logger.info("=== JPX投資部門別データ収集を開始 ===")

        # 注: 実際の実装では、JPXサイトの構造を調査して
        # 正しいCSVダウンロードURLを特定する必要があります

        # サンプル実装：手動でCSVファイルをダウンロードする方法を案内
        logger.info("""
        【重要】実際のデータ取得手順:

        1. JPXサイトにアクセス:
           https://www.jpx.co.jp/markets/statistics-equities/investor-type/

        2. 「週間」タブから最新のCSVファイルをダウンロード

        3. ダウンロードしたCSVファイルを以下のディレクトリに配置:
           {0}

        4. このスクリプトで手動CSVを読み込み:
           python -m src.data_collectors.jpx_investor --file <ファイル名>
        """.format(DATA_DIR))

        # 自動取得を試みる（実装が完了した場合）
        csv_url = self.fetch_csv_url()
        if csv_url:
            file_path = self.download_csv(csv_url)
            if file_path:
                df = self.parse_csv(file_path)
                if df is not None:
                    self.save_to_database(df)

        logger.info("=== データ収集完了 ===")


def main():
    """メイン関数"""
    import argparse

    parser = argparse.ArgumentParser(description="JPX投資部門別データ収集")
    parser.add_argument("--file", help="ローカルCSVファイルを指定")

    args = parser.parse_args()

    collector = JPXInvestorDataCollector()

    if args.file:
        # ローカルファイルを処理
        file_path = Path(args.file)
        if file_path.exists():
            df = collector.parse_csv(file_path)
            if df is not None:
                collector.save_to_database(df)
        else:
            logger.error(f"ファイルが見つかりません: {file_path}")
    else:
        # 自動収集を実行
        collector.run()


if __name__ == "__main__":
    main()
