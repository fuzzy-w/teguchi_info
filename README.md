# 機関投資家手口分析アプリ

JPX（日本取引所グループ）公開データに基づき、機関投資家の先物・オプション手口情報と裁定残高を分析し、今後の市場動向を予測するWebアプリケーションです。

## 概要

### 主な機能

**データ収集**
- 投資部門別売買状況（海外投資家、個人投資家等の動向）
- 裁定取引残高（裁定買い残・売り残）
- デリバティブ取引参加者別取引高

**分析機能**
- 海外投資家のネットポジション計算
- 裁定残高の推移分析
- 需給バランス指標の算出
- 複合シグナル生成（買い/売り/中立）

**可視化**
- 時系列チャート表示
- 投資部門別の売買動向グラフ
- シグナルダッシュボード

## 取得可能データと制約

### 取得できるデータ（無償）

**JPX公式データ**
- 投資部門別売買状況（週次）
- 裁定取引残高（週次）
- 取引参加者別取引高（日次）

**更新頻度**
- 投資部門別：毎週木曜日更新（前週分）
- 裁定取引：毎週金曜日更新（前週末分）

### 制約事項

**時間解像度**
- 日次以下の動きは追えません
- リアルタイム分析には不向き

**適用範囲**
- 中長期投資（数週間〜数ヶ月）の判断材料向け
- スイングトレード（数日〜数週間）の参考指標
- デイトレードには不向き

**予測精度**
- 過去のパターンに基づく傾向分析
- 100%の予測は不可能（免責事項参照）

## 技術スタック

### バックエンド
- Python 3.11+
- Flask（Webフレームワーク）
- SQLite（データベース）
- pandas（データ処理）
- BeautifulSoup4（Webスクレイピング）

### フロントエンド
- HTML5 + Bootstrap 5
- Chart.js（チャート描画）
- Vanilla JavaScript

### デプロイ
- Render.com 無料プラン対応
- Docker対応（将来対応予定）

## プロジェクト構造

```
teguchi_info/
├── src/
│   ├── data_collectors/      # データ収集モジュール
│   │   ├── jpx_investor.py   # 投資部門別データ取得
│   │   ├── jpx_arbitrage.py  # 裁定取引データ取得
│   │   └── jpx_derivatives.py # デリバティブ手口データ取得
│   ├── database/              # データベース関連
│   │   ├── models.py         # データモデル定義
│   │   └── init_db.py        # DB初期化スクリプト
│   ├── analysis/              # 分析ロジック
│   │   ├── indicators.py     # 指標計算
│   │   └── signals.py        # シグナル生成ロジック
│   └── web/                   # Webアプリケーション
│       ├── app.py            # Flaskアプリ本体
│       ├── routes.py         # APIエンドポイント
│       ├── templates/        # HTMLテンプレート
│       └── static/           # CSS/JavaScript
├── data/                      # データ格納ディレクトリ
├── tests/                     # テストコード
├── requirements.txt           # Python依存パッケージ
├── config.py                  # 設定ファイル
└── run.py                     # アプリ起動スクリプト
```

## セットアップ

### 前提条件
- Python 3.11以上
- pip

### インストール手順

```bash
# リポジトリをクローン
git clone <repository-url>
cd teguchi_info

# 仮想環境を作成（推奨）
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 依存パッケージをインストール
pip install -r requirements.txt

# データベースを初期化
python -m src.database.init_db

# アプリケーションを起動
python run.py
```

ブラウザで `http://localhost:5000` にアクセスしてください。

## 使い方

### データ収集

**手動実行**
```bash
# 投資部門別データを取得
python -m src.data_collectors.jpx_investor

# 裁定取引データを取得
python -m src.data_collectors.jpx_arbitrage
```

**自動更新（Cron設定例）**
```bash
# 毎週金曜日 9:00にデータ更新
0 9 * * 5 cd /path/to/teguchi_info && /path/to/venv/bin/python -m src.data_collectors.jpx_investor
0 9 * * 5 cd /path/to/teguchi_info && /path/to/venv/bin/python -m src.data_collectors.jpx_arbitrage
```

### 分析実行

Webダッシュボードから以下の操作が可能：
- 最新の需給状況を確認
- 過去の推移をチャートで表示
- シグナル（買い/売り/中立）を確認

## 分析ロジック

### 基本指標

**海外投資家ネットポジション**
- 計算式：買い金額 - 売り金額
- 判定：ネット買い越しが大きいほど強気

**裁定解消圧力**
- 裁定買い残が高水準 → 将来の売り圧力
- 裁定売り残が高水準 → 将来の買い圧力

### シグナル生成ロジック（例）

**買いシグナル条件**
1. 海外投資家が2週連続で1,000億円以上買い越し
2. かつ裁定買い残が減少傾向
3. かつ日経平均が25日移動平均より上

**売りシグナル条件**
1. 海外投資家が2週連続で1,000億円以上売り越し
2. かつ裁定買い残が3兆円超
3. かつ日経平均が25日移動平均より下

## 免責事項

**重要：投資判断は自己責任で**

このアプリケーションは教育・研究目的で開発されています。

- 本アプリの分析結果は参考情報であり、投資助言ではありません
- 過去のデータに基づく分析であり、将来の市場動向を保証するものではありません
- 投資による損失について、開発者は一切の責任を負いません
- 実際の投資判断は、ご自身の責任で行ってください
- 本アプリの利用により生じたいかなる損害についても責任を負いかねます

## ライセンス

MIT License

## 開発者向け情報

### テスト実行
```bash
pytest tests/
```

### 今後の拡張予定
- [ ] Put-Call Ratio（PCR）の簡易計算
- [ ] バックテスト機能
- [ ] メール/LINE通知機能
- [ ] 複数指標の組み合わせ最適化
- [ ] TimescaleDBへの移行（データ量増加時）

## 参考リンク

- [JPX 投資部門別売買状況](https://www.jpx.co.jp/markets/statistics-equities/investor-type/)
- [JPX 裁定取引](https://www.jpx.co.jp/markets/statistics-equities/program/)
- [JPX デリバティブ市場](https://www.jpx.co.jp/markets/derivatives/)

## お問い合わせ

バグ報告や機能要望は、GitHubのIssuesでお願いします。
