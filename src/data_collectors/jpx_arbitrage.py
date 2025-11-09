"""
JPX裁定取引残高データ取得モジュール

JPX公式サイトから裁定取引（買い残・売り残）データを取得し、
データベースに保存します。
"""
import sys
from pathlib import Path
from datetime import datetime
import time
import logging

import requests
from bs4 import BeautifulSoup
import pandas as pd

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config import JPX_URLS, COLLECTION_CONFIG, DATA_DIR, SQLALCHEMY_DATABASE_URI
from src.database.models import get_engine, get_session, ArbitrageData

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JPXArbitrageDataCollector:
    """JPX裁定取引データ収集クラス"""

    def __init__(self):
        self.base_url = JPX_URLS["arbitrage"]
        self.timeout = COLLECTION_CONFIG["timeout"]
        self.max_retries = COLLECTION_CONFIG["max_retries"]
        self.retry_delay = COLLECTION_CONFIG["retry_delay"]
        self.headers = {"User-Agent": COLLECTION_CONFIG["user_agent"]}
        self.engine = get_engine(SQLALCHEMY_DATABASE_URI)

    def fetch_excel_url(self):
        """
        JPXサイトから裁定取引データのExcelファイルURLを取得
        """
        logger.info(f"JPXサイトにアクセスしています: {self.base_url}")

        try:
            response = requests.get(self.base_url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, "html.parser")

            # Excelファイルへのリンクを検索
            excel_links = []
            for link in soup.find_all("a", href=True):
                href = link["href"]
                # Excel形式のファイルを探す
                if any(ext in href.lower() for ext in [".xls", ".xlsx"]):
                    if href.startswith("/"):
                        href = f"https://www.jpx.co.jp{href}"
                    elif not href.startswith("http"):
                        href = f"https://www.jpx.co.jp/markets/statistics-equities/program/{href}"
                    excel_links.append(href)

            if excel_links:
                logger.info(f"Excelリンクを発見: {excel_links[0]}")
                return excel_links[0]
            else:
                logger.warning("Excelリンクが見つかりませんでした")
                return None

        except Exception as e:
            logger.error(f"Excelリンク取得エラー: {e}")
            return None

    def download_excel(self, excel_url):
        """Excelファイルをダウンロード"""
        logger.info(f"Excelファイルをダウンロード: {excel_url}")

        for attempt in range(self.max_retries):
            try:
                response = requests.get(excel_url, headers=self.headers, timeout=self.timeout)
                response.raise_for_status()

                # Excelファイルを保存
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_path = DATA_DIR / f"arbitrage_data_{timestamp}.xlsx"

                with open(file_path, "wb") as f:
                    f.write(response.content)

                logger.info(f"Excelファイルを保存: {file_path}")
                return file_path

            except Exception as e:
                logger.warning(f"ダウンロード試行 {attempt + 1}/{self.max_retries} 失敗: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                else:
                    logger.error("Excelダウンロードに失敗しました")
                    return None

    def parse_excel(self, file_path):
        """
        Excelファイルをパースし てDataFrameに変換

        注: JPXのExcelフォーマットに応じて調整が必要です。
        """
        logger.info(f"Excelファイルをパース: {file_path}")

        try:
            # Excelを読み込み（シート名に応じて調整）
            # 通常、裁定取引データは特定のシートに含まれている
            xls = pd.ExcelFile(file_path)
            logger.info(f"シート一覧: {xls.sheet_names}")

            # 最初のシートまたは特定のシート名を使用
            df = pd.read_excel(file_path, sheet_name=0, header=None)

            logger.info(f"データ行数: {len(df)}")
            logger.info(f"最初の数行:\n{df.head()}")

            return df

        except Exception as e:
            logger.error(f"Excelパースエラー: {e}")
            return None

    def save_to_database(self, df):
        """
        DataFrameのデータをデータベースに保存

        注: 実際のExcel構造に応じてデータ抽出ロジックを調整してください
        """
        logger.info("データベースに保存中...")

        session = get_session(self.engine)
        saved_count = 0

        try:
            # Excelの構造を分析して、データ行を特定
            # JPXのExcelは通常、ヘッダー行と説明行の後にデータが続く

            # サンプル: 特定の行からデータを読み取る
            # 実際のフォーマットに応じて調整が必要
            for idx, row in df.iterrows():
                try:
                    # 日付列を探す（最初の列が日付の場合が多い）
                    date_value = row[0]

                    # 日付として解析できるかチェック
                    if pd.isna(date_value):
                        continue

                    try:
                        trade_date = pd.to_datetime(date_value).date()
                    except:
                        continue

                    # 既存データをチェック
                    existing = session.query(ArbitrageData).filter_by(date=trade_date).first()

                    if existing:
                        logger.debug(f"データが既に存在: {trade_date}")
                        continue

                    # サンプル: 列インデックスでデータを取得（実際の構造に応じて調整）
                    # 通常: [日付, 裁定買い残(金額), 裁定買い残(株数), 裁定売り残(金額), 裁定売り残(株数)]
                    arbitrage_buy_val = self._parse_float(row.get(1, 0))
                    arbitrage_buy_vol = self._parse_float(row.get(2, 0))
                    arbitrage_sell_val = self._parse_float(row.get(3, 0))
                    arbitrage_sell_vol = self._parse_float(row.get(4, 0))

                    # ネットポジションを計算
                    net_value = None
                    if arbitrage_buy_val is not None and arbitrage_sell_val is not None:
                        net_value = arbitrage_buy_val - arbitrage_sell_val

                    net_volume = None
                    if arbitrage_buy_vol is not None and arbitrage_sell_vol is not None:
                        net_volume = arbitrage_buy_vol - arbitrage_sell_vol

                    # 新規データ作成
                    data = ArbitrageData(
                        date=trade_date,
                        arbitrage_buy_value=arbitrage_buy_val,
                        arbitrage_buy_volume=arbitrage_buy_vol,
                        arbitrage_sell_value=arbitrage_sell_val,
                        arbitrage_sell_volume=arbitrage_sell_vol,
                        arbitrage_net_value=net_value,
                        arbitrage_net_volume=net_volume,
                    )

                    session.add(data)
                    saved_count += 1

                except Exception as e:
                    logger.debug(f"行のパースをスキップ (idx={idx}): {e}")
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
        logger.info("=== JPX裁定取引データ収集を開始 ===")

        logger.info("""
        【重要】実際のデータ取得手順:

        1. JPXサイトにアクセス:
           https://www.jpx.co.jp/markets/statistics-equities/program/

        2. 「裁定取引に係る現物ポジション」セクションからExcelファイルをダウンロード

        3. ダウンロードしたExcelファイルを以下のディレクトリに配置:
           {0}

        4. このスクリプトで手動Excelを読み込み:
           python -m src.data_collectors.jpx_arbitrage --file <ファイル名>
        """.format(DATA_DIR))

        # 自動取得を試みる
        excel_url = self.fetch_excel_url()
        if excel_url:
            file_path = self.download_excel(excel_url)
            if file_path:
                df = self.parse_excel(file_path)
                if df is not None:
                    self.save_to_database(df)

        logger.info("=== データ収集完了 ===")


def main():
    """メイン関数"""
    import argparse

    parser = argparse.ArgumentParser(description="JPX裁定取引データ収集")
    parser.add_argument("--file", help="ローカルExcelファイルを指定")

    args = parser.parse_args()

    collector = JPXArbitrageDataCollector()

    if args.file:
        # ローカルファイルを処理
        file_path = Path(args.file)
        if file_path.exists():
            df = collector.parse_excel(file_path)
            if df is not None:
                collector.save_to_database(df)
        else:
            logger.error(f"ファイルが見つかりません: {file_path}")
    else:
        # 自動収集を実行
        collector.run()


if __name__ == "__main__":
    main()
