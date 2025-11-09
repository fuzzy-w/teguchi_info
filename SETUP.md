# セットアップガイド

## 必要な環境

- Python 3.11以上
- pip

## インストール手順

### 1. リポジトリのクローン

```bash
git clone <repository-url>
cd teguchi_info
```

### 2. 仮想環境の作成（推奨）

```bash
# 仮想環境を作成
python -m venv venv

# 仮想環境を有効化
# Linux/Mac:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### 3. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 4. 環境変数の設定（オプション）

```bash
# .env.exampleをコピー
cp .env.example .env

# .envファイルを編集して設定をカスタマイズ
# 例: FLASK_DEBUG=True など
```

### 5. データベースの初期化

```bash
python -m src.database.init_db
```

成功すると以下のメッセージが表示されます：
```
データベースが作成されました: sqlite:///〜/data/market_data.db
✓ 以下のテーブルが作成されました:
  - investor_trading_data (投資部門別売買状況)
  - arbitrage_data (裁定取引残高)
  - derivatives_participant_data (デリバティブ取引参加者)
  - market_signals (市場シグナル)
```

## データ収集

### JPXからデータを取得

現在、JPXサイトの構造により、自動データ取得は完全には実装されていません。
以下の手順で手動でデータを取得してください：

#### 投資部門別売買状況データ

1. JPXサイトにアクセス
   https://www.jpx.co.jp/markets/statistics-equities/investor-type/

2. 「週間」タブから最新のCSVファイルをダウンロード

3. ダウンロードしたCSVファイルを `data/` ディレクトリに配置

4. データをインポート
   ```bash
   python -m src.data_collectors.jpx_investor --file data/<ファイル名>.csv
   ```

#### 裁定取引残高データ

1. JPXサイトにアクセス
   https://www.jpx.co.jp/markets/statistics-equities/program/

2. 「裁定取引に係る現物ポジション」セクションからExcelファイルをダウンロード

3. ダウンロードしたExcelファイルを `data/` ディレクトリに配置

4. データをインポート
   ```bash
   python -m src.data_collectors.jpx_arbitrage --file data/<ファイル名>.xlsx
   ```

### データ収集の自動化（Cron例）

```bash
# crontabに追加
# 毎週金曜日 9:00にデータ更新を試行
0 9 * * 5 cd /path/to/teguchi_info && /path/to/venv/bin/python -m src.data_collectors.jpx_investor
0 9 * * 5 cd /path/to/teguchi_info && /path/to/venv/bin/python -m src.data_collectors.jpx_arbitrage
```

## アプリケーションの起動

```bash
python run.py
```

ブラウザで以下にアクセス：
```
http://localhost:5000
```

## トラブルシューティング

### データベースエラー

データベースファイルが破損している場合：
```bash
rm data/market_data.db
python -m src.database.init_db
```

### Pythonパスエラー

各スクリプトの先頭でプロジェクトルートをパスに追加していますが、
それでもエラーが出る場合：

```bash
export PYTHONPATH="${PYTHONPATH}:/path/to/teguchi_info"
```

### ポート競合

別のポートで起動する場合：
```bash
# .envファイルで設定
FLASK_PORT=8000

# または環境変数で指定
FLASK_PORT=8000 python run.py
```

## テストの実行（今後実装予定）

```bash
pytest tests/
```

## 次のステップ

1. データを定期的に更新する
2. 分析ロジックをカスタマイズする
3. バックテストを実行して有効性を検証する
4. アラート機能を追加する

## サポート

問題が発生した場合は、GitHubのIssuesで報告してください。
