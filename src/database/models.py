"""
データベースモデル定義
"""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

Base = declarative_base()


class InvestorTradingData(Base):
    """投資部門別売買状況データ"""
    __tablename__ = "investor_trading_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, index=True)

    # 海外投資家（Foreign Investors）
    foreign_buy_value = Column(Float)  # 買い金額（百万円）
    foreign_sell_value = Column(Float)  # 売り金額（百万円）
    foreign_net_value = Column(Float)  # 差引（百万円）

    # 個人投資家（Individual Investors）
    individual_buy_value = Column(Float)
    individual_sell_value = Column(Float)
    individual_net_value = Column(Float)

    # 信託銀行（Trust Banks）
    trust_buy_value = Column(Float)
    trust_sell_value = Column(Float)
    trust_net_value = Column(Float)

    # 事業法人（Business Corporations）
    business_buy_value = Column(Float)
    business_sell_value = Column(Float)
    business_net_value = Column(Float)

    # 証券会社（Securities Companies）
    securities_buy_value = Column(Float)
    securities_sell_value = Column(Float)
    securities_net_value = Column(Float)

    # その他（Others）
    other_buy_value = Column(Float)
    other_sell_value = Column(Float)
    other_net_value = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<InvestorTradingData(date={self.date}, foreign_net={self.foreign_net_value})>"


class ArbitrageData(Base):
    """裁定取引残高データ"""
    __tablename__ = "arbitrage_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True, index=True)

    # 裁定買い残
    arbitrage_buy_value = Column(Float)  # 金額（百万円）
    arbitrage_buy_volume = Column(Float)  # 株数（千株）

    # 裁定売り残
    arbitrage_sell_value = Column(Float)  # 金額（百万円）
    arbitrage_sell_volume = Column(Float)  # 株数（千株）

    # ネットポジション
    arbitrage_net_value = Column(Float)  # 金額（百万円）
    arbitrage_net_volume = Column(Float)  # 株数（千株）

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<ArbitrageData(date={self.date}, buy={self.arbitrage_buy_value}, sell={self.arbitrage_sell_value})>"


class DerivativesParticipantData(Base):
    """デリバティブ取引参加者別取引高データ"""
    __tablename__ = "derivatives_participant_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)
    product = Column(String(100))  # 商品名（日経225先物、TOPIX先物等）
    participant_name = Column(String(200))  # 取引参加者名
    rank = Column(Integer)  # ランキング順位

    # 取引高
    buy_volume = Column(Float)  # 買い取引高
    sell_volume = Column(Float)  # 売り取引高
    total_volume = Column(Float)  # 合計取引高

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<DerivativesParticipant(date={self.date}, product={self.product}, participant={self.participant_name})>"


class MarketSignal(Base):
    """市場シグナルデータ（分析結果）"""
    __tablename__ = "market_signals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)

    # シグナルタイプ（buy: 買い、sell: 売り、neutral: 中立）
    signal_type = Column(String(20))

    # シグナル強度（0-100）
    signal_strength = Column(Float)

    # 根拠となる指標
    foreign_net_position = Column(Float)  # 海外投資家ネットポジション
    arbitrage_buy_balance = Column(Float)  # 裁定買い残高
    arbitrage_sell_balance = Column(Float)  # 裁定売り残高

    # 分析メッセージ
    analysis_message = Column(String(500))

    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<MarketSignal(date={self.date}, type={self.signal_type}, strength={self.signal_strength})>"


# データベース接続ヘルパー関数
def get_engine(database_uri):
    """データベースエンジンを取得"""
    return create_engine(database_uri, echo=False)


def get_session(engine):
    """データベースセッションを取得"""
    Session = sessionmaker(bind=engine)
    return Session()


def create_tables(engine):
    """全テーブルを作成"""
    Base.metadata.create_all(engine)


def drop_tables(engine):
    """全テーブルを削除"""
    Base.metadata.drop_all(engine)
