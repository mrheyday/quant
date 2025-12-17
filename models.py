"""
Database models for the Quantum DeFi trading platform.
Supports blockchain trades, positions, market data, and ML predictions.
"""

import os
import logging
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    DateTime,
    Numeric,
    Boolean,
    Text,
    ForeignKey,
    Index,
    JSON,
    BigInteger,
    Enum as SQLEnum
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.pool import QueuePool
import enum

DATABASE_URL = os.environ.get("DATABASE_URL", "")

engine = None
SessionLocal = None

if DATABASE_URL:
    engine = create_engine(
        DATABASE_URL,
        poolclass=QueuePool,
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
        pool_pre_ping=True
    )

Base = declarative_base()

if engine:
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class ChainType(enum.Enum):
    ETHEREUM = "ethereum"
    ARBITRUM = "arbitrum"
    OPTIMISM = "optimism"
    BASE = "base"
    ZKSYNC = "zksync"
    POLYGON_ZKEVM = "polygon_zkevm"
    LINEA = "linea"
    SCROLL = "scroll"
    POLYGON = "polygon"
    BSC = "bnb"
    AVALANCHE = "avalanche"


class OrderSide(enum.Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(enum.Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StrategyType(enum.Enum):
    ARBITRAGE = "arbitrage"
    MARKET_MAKING = "market_making"
    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"
    QUANTUM_OPTIMIZED = "quantum_optimized"


class Trade(Base):
    """Records of executed trades across chains."""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    tx_hash = Column(String(66), unique=True, nullable=False, index=True)
    chain = Column(SQLEnum(ChainType), nullable=False, index=True)
    block_number = Column(BigInteger, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    token_in = Column(String(42), nullable=False)
    token_out = Column(String(42), nullable=False)
    amount_in = Column(Numeric(78, 18), nullable=False)
    amount_out = Column(Numeric(78, 18), nullable=False)
    
    side = Column(SQLEnum(OrderSide), nullable=False)
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.PENDING)
    gas_used = Column(BigInteger)
    gas_price = Column(Numeric(78, 18))
    
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=True)
    strategy = relationship("Strategy", back_populates="trades")
    
    profit_loss = Column(Numeric(78, 18))
    notes = Column(Text)
    
    __table_args__ = (
        Index("ix_trades_chain_timestamp", "chain", "timestamp"),
        Index("ix_trades_tokens", "token_in", "token_out"),
    )


class Position(Base):
    """Current holdings and positions across chains."""
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    chain = Column(SQLEnum(ChainType), nullable=False, index=True)
    token_address = Column(String(42), nullable=False, index=True)
    token_symbol = Column(String(20))
    
    balance = Column(Numeric(78, 18), nullable=False, default=0)
    avg_entry_price = Column(Numeric(78, 18))
    current_price = Column(Numeric(78, 18))
    unrealized_pnl = Column(Numeric(78, 18))
    
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_positions_chain_token", "chain", "token_address", unique=True),
    )


class MarketData(Base):
    """Historical and real-time market data for ML training."""
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, index=True)
    chain = Column(SQLEnum(ChainType), nullable=False)
    pair = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    
    open_price = Column(Numeric(78, 18), nullable=False)
    high_price = Column(Numeric(78, 18), nullable=False)
    low_price = Column(Numeric(78, 18), nullable=False)
    close_price = Column(Numeric(78, 18), nullable=False)
    volume = Column(Numeric(78, 18))
    
    liquidity = Column(Numeric(78, 18))
    spread = Column(Numeric(78, 18))
    
    __table_args__ = (
        Index("ix_market_data_pair_time", "pair", "timestamp"),
        Index("ix_market_data_chain_pair", "chain", "pair"),
    )


class ArbitrageOpportunity(Base):
    """Detected cross-chain arbitrage opportunities."""
    __tablename__ = "arbitrage_opportunities"

    id = Column(Integer, primary_key=True, index=True)
    detected_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    source_chain = Column(SQLEnum(ChainType), nullable=False)
    target_chain = Column(SQLEnum(ChainType), nullable=False)
    token_address = Column(String(42), nullable=False)
    
    source_price = Column(Numeric(78, 18), nullable=False)
    target_price = Column(Numeric(78, 18), nullable=False)
    spread_percent = Column(Numeric(10, 4), nullable=False)
    
    estimated_profit = Column(Numeric(78, 18))
    gas_cost_estimate = Column(Numeric(78, 18))
    net_profit_estimate = Column(Numeric(78, 18))
    
    executed = Column(Boolean, default=False)
    trade_id = Column(Integer, ForeignKey("trades.id"), nullable=True)
    
    confidence_score = Column(Numeric(5, 4))
    quantum_optimized = Column(Boolean, default=False)
    
    __table_args__ = (
        Index("ix_arb_chains", "source_chain", "target_chain"),
        Index("ix_arb_profit", "net_profit_estimate"),
    )


class Strategy(Base):
    """Trading strategies including quantum-optimized ones."""
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    type = Column(SQLEnum(StrategyType), nullable=False)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    parameters = Column(JSON)
    quantum_circuit_id = Column(String(100))
    
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    total_profit = Column(Numeric(78, 18), default=0)
    max_drawdown = Column(Numeric(10, 4))
    sharpe_ratio = Column(Numeric(10, 4))
    
    trades = relationship("Trade", back_populates="strategy")


class MLPrediction(Base):
    """Machine learning model predictions."""
    __tablename__ = "ml_predictions"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False, index=True)
    prediction_time = Column(DateTime, default=datetime.utcnow, index=True)
    
    chain = Column(SQLEnum(ChainType))
    pair = Column(String(50), index=True)
    
    predicted_direction = Column(String(10))
    predicted_price = Column(Numeric(78, 18))
    confidence = Column(Numeric(5, 4))
    
    actual_price = Column(Numeric(78, 18))
    actual_direction = Column(String(10))
    prediction_error = Column(Numeric(10, 6))
    
    features_used = Column(JSON)
    quantum_enhanced = Column(Boolean, default=False)


class QuantumJob(Base):
    """Track quantum computing jobs for optimization."""
    __tablename__ = "quantum_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(100), unique=True, index=True)
    framework = Column(String(50))
    
    submitted_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    status = Column(String(20), default="pending")
    
    circuit_type = Column(String(50))
    num_qubits = Column(Integer)
    num_shots = Column(Integer)
    
    input_parameters = Column(JSON)
    result = Column(JSON)
    error_message = Column(Text)


def init_db():
    """Initialize database tables."""
    if engine is None:
        logging.warning("Database engine not initialized - skipping table creation")
        return
    try:
        Base.metadata.create_all(bind=engine)
        logging.info("Database tables initialized successfully")
    except Exception as e:
        logging.error(f"Failed to initialize database tables: {e}")
        # Don't raise - allow app to start even if DB initialization fails


def get_db():
    """Dependency for FastAPI to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
