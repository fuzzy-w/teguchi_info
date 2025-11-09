# 開発ガイド

## プロジェクト構造の詳細

```
teguchi_info/
├── src/
│   ├── data_collectors/      # データ収集モジュール
│   │   ├── jpx_investor.py   # 投資部門別データ取得
│   │   ├── jpx_arbitrage.py  # 裁定取引データ取得
│   │   └── jpx_derivatives.py # デリバティブ手口（将来対応）
│   │
│   ├── database/              # データベース関連
│   │   ├── models.py         # SQLAlchemyモデル定義
│   │   └── init_db.py        # DB初期化スクリプト
│   │
│   ├── analysis/              # 分析ロジック
│   │   ├── indicators.py     # 指標計算（ネットポジション等）
│   │   └── signals.py        # シグナル生成ロジック
│   │
│   └── web/                   # Webアプリケーション
│       ├── app.py            # Flaskアプリ本体
│       ├── routes.py         # APIエンドポイント定義
│       ├── templates/        # HTMLテンプレート
│       │   └── index.html
│       └── static/           # 静的ファイル
│           ├── css/          # スタイルシート
│           └── js/           # JavaScriptファイル
│               └── app.js
│
├── data/                      # データ格納（.gitignore対象）
├── tests/                     # テストコード（将来実装）
├── config.py                  # アプリケーション設定
├── requirements.txt           # Python依存パッケージ
├── run.py                     # アプリ起動スクリプト
├── README.md                  # プロジェクト概要
├── SETUP.md                   # セットアップガイド
└── DEVELOPMENT.md             # 開発ガイド（本ファイル）
```

## 開発の拡張ポイント

### 1. 新しいデータソースの追加

新しいデータ取得モジュールを追加する場合：

```python
# src/data_collectors/new_source.py

class NewDataCollector:
    def __init__(self):
        self.engine = get_engine(SQLALCHEMY_DATABASE_URI)

    def fetch_data(self):
        # データ取得ロジック
        pass

    def save_to_database(self, data):
        # データベース保存ロジック
        pass
```

データベースモデルも追加：
```python
# src/database/models.py に追加

class NewDataModel(Base):
    __tablename__ = "new_data"
    # カラム定義
```

### 2. 新しい分析指標の追加

```python
# src/analysis/indicators.py に追加

def calculate_new_indicator(self):
    """新しい指標を計算"""
    # 計算ロジック
    pass
```

### 3. 新しいシグナルロジックの追加

```python
# src/analysis/signals.py に追加

def generate_advanced_signal(self):
    """より高度なシグナル生成"""
    # 複数指標を組み合わせたロジック
    pass
```

### 4. 新しいAPIエンドポイントの追加

```python
# src/web/routes.py に追加

@app.route("/api/new-endpoint", methods=["GET"])
def new_endpoint():
    """新しいエンドポイント"""
    # ロジック
    return jsonify(result)
```

### 5. フロントエンドの拡張

新しいチャートや表示要素を追加：

```html
<!-- src/web/templates/index.html に追加 -->
<div class="card">
    <div class="card-body">
        <h5>新しい分析結果</h5>
        <canvas id="newChart"></canvas>
    </div>
</div>
```

```javascript
// src/web/static/js/app.js に追加

async function loadNewData() {
    const response = await fetch('/api/new-endpoint');
    const data = await response.json();
    renderNewChart(data);
}
```

## カスタマイズ例

### シグナル生成ロジックのカスタマイズ

`config.py` の設定を変更：

```python
ANALYSIS_CONFIG = {
    # 海外投資家の閾値を変更
    "foreign_net_buy_threshold": 1500,  # デフォルト: 1000

    # 裁定買い残の警戒レベルを変更
    "arbitrage_buy_alert_level": 3.5,  # デフォルト: 3.0

    # 移動平均期間を変更
    "moving_average_weeks": 8,  # デフォルト: 4
}
```

### データ更新頻度の変更

フロントエンドの更新間隔を変更：

```javascript
// src/web/static/js/app.js

// デフォルト: 5分
setInterval(loadSignal, 5 * 60 * 1000);

// 変更例: 10分
setInterval(loadSignal, 10 * 60 * 1000);
```

## バックテストの実装（将来拡張）

```python
# src/analysis/backtest.py（新規作成）

class Backtester:
    """シグナルのバックテストを実行"""

    def __init__(self, start_date, end_date):
        self.start_date = start_date
        self.end_date = end_date

    def run_backtest(self):
        """バックテストを実行し、勝率や収益率を計算"""
        # 実装予定
        pass

    def calculate_metrics(self):
        """パフォーマンス指標を計算"""
        # 勝率、最大ドローダウン、シャープレシオ等
        pass
```

## 機械学習モデルの統合（将来拡張）

```python
# src/analysis/ml_models.py（新規作成）

from sklearn.ensemble import RandomForestClassifier

class MLSignalGenerator:
    """機械学習ベースのシグナル生成"""

    def __init__(self):
        self.model = RandomForestClassifier()

    def train(self, X, y):
        """モデルを訓練"""
        self.model.fit(X, y)

    def predict(self, features):
        """シグナルを予測"""
        return self.model.predict(features)
```

## データベースのマイグレーション

SQLAlchemyのAlembicを使用したマイグレーション（将来対応）：

```bash
# Alembicをインストール
pip install alembic

# マイグレーション環境を初期化
alembic init migrations

# マイグレーションを作成
alembic revision --autogenerate -m "Add new table"

# マイグレーションを適用
alembic upgrade head
```

## コーディング規約

### Pythonコード

- PEP 8スタイルガイドに従う
- 関数とクラスにはdocstringを必ず記述
- 型ヒントを使用（Python 3.11+）

```python
def calculate_indicator(data: pd.DataFrame, window: int = 4) -> pd.Series:
    """
    指標を計算

    Args:
        data: 入力データ
        window: ウィンドウサイズ

    Returns:
        計算結果のSeries
    """
    return data.rolling(window=window).mean()
```

### JavaScript

- モダンES6+構文を使用
- async/awaitでAPI呼び出し
- 関数名はcamelCase

```javascript
async function fetchData(endpoint) {
    try {
        const response = await fetch(endpoint);
        return await response.json();
    } catch (error) {
        console.error('Error:', error);
        return null;
    }
}
```

## テストの追加

```python
# tests/test_indicators.py（新規作成）

import pytest
from src.analysis.indicators import MarketIndicators

def test_foreign_net_position():
    """海外投資家ネットポジション計算のテスト"""
    indicators = MarketIndicators()
    result = indicators.calculate_foreign_net_position()
    assert result is not None
```

## デプロイ

### Render.comへのデプロイ

`render.yaml` を作成（将来対応）：

```yaml
services:
  - type: web
    name: teguchi-info
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python run.py
    envVars:
      - key: FLASK_DEBUG
        value: false
```

### Dockerコンテナ化

`Dockerfile` を作成（将来対応）：

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "run.py"]
```

## コントリビューション

プルリクエストを歓迎します。大きな変更の場合は、まずIssueで議論してください。

1. フォークする
2. フィーチャーブランチを作成 (`git checkout -b feature/amazing-feature`)
3. コミット (`git commit -m 'Add amazing feature'`)
4. プッシュ (`git push origin feature/amazing-feature`)
5. プルリクエストを開く
