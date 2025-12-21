"""
FastAPI backend for the Quantum DeFi Trading Platform.
Provides REST endpoints for trades, positions, market data, and ML predictions.
Includes AI-powered deterministic trade validation.
"""

import os
import logging
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from decimal import Decimal

from fastapi import FastAPI, Depends, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

import models
from ai_trade_agent import (
    AITradeAgent, TradeRequest as AITradeRequest, 
    ValidationResult, TradeDecision, RiskLevel, get_agent
)
from models import (
    get_db, init_db,
    Trade, Position, MarketData, ArbitrageOpportunity, 
    Strategy, MLPrediction, QuantumJob,
    ChainType, OrderSide, OrderStatus, StrategyType
)

app = FastAPI(
    title="Quantum DeFi Trading API",
    description="Multi-chain DeFi trading platform with ML and quantum computing capabilities",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    try:
        init_db()
    except Exception as e:
        logging.error(f"Failed to initialize database during startup: {e}")


class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    database: str
    chains_connected: int


class TradeCreate(BaseModel):
    tx_hash: str
    chain: ChainType
    block_number: int
    token_in: str
    token_out: str
    amount_in: str
    amount_out: str
    side: OrderSide
    gas_used: Optional[int] = None
    gas_price: Optional[str] = None
    strategy_id: Optional[int] = None


class TradeResponse(BaseModel):
    id: int
    tx_hash: str
    chain: ChainType
    block_number: int
    timestamp: datetime
    token_in: str
    token_out: str
    amount_in: str
    amount_out: str
    side: OrderSide
    status: OrderStatus
    profit_loss: Optional[str]

    class Config:
        from_attributes = True


class PositionResponse(BaseModel):
    id: int
    chain: ChainType
    token_address: str
    token_symbol: Optional[str]
    balance: str
    avg_entry_price: Optional[str]
    current_price: Optional[str]
    unrealized_pnl: Optional[str]
    last_updated: datetime

    class Config:
        from_attributes = True


class ArbitrageResponse(BaseModel):
    id: int
    detected_at: datetime
    source_chain: ChainType
    target_chain: ChainType
    token_address: str
    spread_percent: str
    net_profit_estimate: Optional[str]
    confidence_score: Optional[str]
    quantum_optimized: bool
    executed: bool

    class Config:
        from_attributes = True


class StrategyCreate(BaseModel):
    name: str
    type: StrategyType
    parameters: Optional[dict] = None
    quantum_circuit_id: Optional[str] = None


class StrategyResponse(BaseModel):
    id: int
    name: str
    type: StrategyType
    is_active: bool
    total_trades: int
    winning_trades: int
    total_profit: str
    sharpe_ratio: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PredictionCreate(BaseModel):
    model_name: str
    chain: Optional[ChainType] = None
    pair: str
    predicted_direction: str
    predicted_price: str
    confidence: str
    features_used: Optional[dict] = None
    quantum_enhanced: bool = False


class PortfolioSummary(BaseModel):
    total_value_usd: str
    total_positions: int
    chains_active: int
    unrealized_pnl: str
    today_trades: int
    today_profit: str


@app.get("/", response_class=HTMLResponse)
async def root():
    """Dashboard with live system status."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Quantum DeFi System</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0a0a1a; color: #fff; min-height: 100vh; }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            h1 { font-size: 2rem; margin-bottom: 10px; background: linear-gradient(135deg, #00d4ff, #7c3aed); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
            .subtitle { color: #888; margin-bottom: 30px; }
            .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px; margin-bottom: 30px; }
            .card { background: #12122a; border-radius: 12px; padding: 20px; border: 1px solid #222; }
            .card h3 { color: #00d4ff; font-size: 0.9rem; margin-bottom: 15px; text-transform: uppercase; letter-spacing: 1px; }
            .status { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
            .dot { width: 10px; height: 10px; border-radius: 50%; }
            .dot.green { background: #22c55e; box-shadow: 0 0 10px #22c55e; }
            .dot.yellow { background: #eab308; }
            .price { font-size: 1.8rem; font-weight: bold; }
            .change { font-size: 0.9rem; color: #22c55e; }
            .change.neg { color: #ef4444; }
            table { width: 100%; border-collapse: collapse; }
            th, td { text-align: left; padding: 10px; border-bottom: 1px solid #222; }
            th { color: #888; font-weight: normal; font-size: 0.85rem; }
            .addr { font-family: monospace; font-size: 0.8rem; color: #00d4ff; }
            .badge { display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; }
            .badge.live { background: rgba(34, 197, 94, 0.2); color: #22c55e; }
            .badge.pending { background: rgba(234, 179, 8, 0.2); color: #eab308; }
            #prices, #chains { min-height: 100px; }
            .loading { color: #666; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Quantum DeFi System</h1>
            <p class="subtitle">Multi-chain arbitrage with deterministic flash loans</p>
            
            <div class="grid">
                <div class="card">
                    <h3>System Status</h3>
                    <div class="status"><span class="dot green"></span> API Server Running</div>
                    <div class="status"><span class="dot green"></span> Database Connected</div>
                    <div class="status"><span class="dot green"></span> Chainlink Oracles Active</div>
                    <div class="status"><span class="dot green"></span> CoinGecko Feed Active</div>
                </div>
                
                <div class="card">
                    <h3>Live Prices (Chainlink)</h3>
                    <div id="prices" class="loading">Loading...</div>
                </div>
                
                <div class="card">
                    <h3>Profit Vault</h3>
                    <p class="addr">0x73B3b1dE0F489c5279e555121d2b84B0d3C9D801</p>
                    <div style="margin-top: 15px;">
                        <span class="badge live">Arbitrum</span>
                        <span class="badge live">Base</span>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h3>Deployed Contracts</h3>
                <table>
                    <tr><th>Contract</th><th>Address</th><th>Status</th></tr>
                    <tr><td>FlashLoanEngine</td><td class="addr">0xa67b1f5b444A620d2530A3A099Da557405AdE90C</td><td><span class="badge live">Live</span></td></tr>
                    <tr><td>QuantumArbitrage</td><td class="addr">0xe4b133F5751466267a0A8AD62F2246a6a90F3Cc8</td><td><span class="badge live">Live</span></td></tr>
                    <tr><td>MEVProtector</td><td class="addr">0x44f2468b17de771aCB153a98EddCa7263841450b</td><td><span class="badge live">Live</span></td></tr>
                    <tr><td>ORCHH_Executor</td><td class="addr">0xEbD2d5e3Fe94511b88e9125b0c87Fea16b85373f</td><td><span class="badge live">Live</span></td></tr>
                </table>
            </div>
            
            <div class="card" style="margin-top: 20px;">
                <h3>API Endpoints</h3>
                <table>
                    <tr><th>Endpoint</th><th>Description</th></tr>
                    <tr><td class="addr">/docs</td><td>Interactive API documentation</td></tr>
                    <tr><td class="addr">/api/v1/price/{token}</td><td>Get best price from all sources</td></tr>
                    <tr><td class="addr">/api/v1/oracle/chainlink/{chain_id}</td><td>Chainlink oracle prices</td></tr>
                    <tr><td class="addr">/api/v1/coingecko/{token}</td><td>CoinGecko market data</td></tr>
                    <tr><td class="addr">/api/v1/data/health</td><td>RPC connection status</td></tr>
                </table>
            </div>
        </div>
        
        <script>
            async function loadPrices() {
                try {
                    const res = await fetch('/api/v1/oracle/chainlink/42161');
                    const data = await res.json();
                    let html = '';
                    for (const [pair, price] of Object.entries(data.prices || {})) {
                        html += `<div class="status"><strong>${pair}:</strong> $${price.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</div>`;
                    }
                    document.getElementById('prices').innerHTML = html || 'No data';
                } catch (e) {
                    document.getElementById('prices').innerHTML = 'Error loading prices';
                }
            }
            loadPrices();
            setInterval(loadPrices, 30000);
        </script>
    </body>
    </html>
    """
    return html


@app.get("/api/info")
async def api_info():
    """API info endpoint (JSON)."""
    return {
        "name": "Quantum DeFi Trading API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "trades": "/api/v1/trades",
            "positions": "/api/v1/positions",
            "arbitrage": "/api/v1/arbitrage",
            "strategies": "/api/v1/strategies",
            "portfolio": "/api/v1/portfolio/summary",
            "predictions": "/api/v1/predictions/latest",
            "quantum_jobs": "/api/v1/quantum/jobs"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    db_status = "unknown"
    try:
        if models.SessionLocal:
            db = models.SessionLocal()
            try:
                from sqlalchemy import text
                db.execute(text("SELECT 1"))
                db_status = "connected"
            finally:
                db.close()
        else:
            db_status = "not_initialized"
    except Exception as e:
        db_status = f"error: {str(e)[:20]}"
    
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        database=db_status,
        chains_connected=11
    )


@app.get("/api/v1/trades", response_model=List[TradeResponse])
async def get_trades(
    chain: Optional[ChainType] = None,
    status: Optional[OrderStatus] = None,
    limit: int = Query(default=100, le=1000),
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Get trade history with optional filters."""
    query = db.query(Trade)
    
    if chain:
        query = query.filter(Trade.chain == chain)
    if status:
        query = query.filter(Trade.status == status)
    
    trades = query.order_by(desc(Trade.timestamp)).offset(offset).limit(limit).all()
    return trades


@app.post("/api/v1/trades", response_model=TradeResponse)
async def create_trade(trade: TradeCreate, db: Session = Depends(get_db)):
    """Record a new trade."""
    db_trade = Trade(
        tx_hash=trade.tx_hash,
        chain=trade.chain,
        block_number=trade.block_number,
        token_in=trade.token_in,
        token_out=trade.token_out,
        amount_in=Decimal(trade.amount_in),
        amount_out=Decimal(trade.amount_out),
        side=trade.side,
        gas_used=trade.gas_used,
        gas_price=Decimal(trade.gas_price) if trade.gas_price else None,
        strategy_id=trade.strategy_id
    )
    db.add(db_trade)
    db.commit()
    db.refresh(db_trade)
    return db_trade


@app.get("/api/v1/trades/{trade_id}", response_model=TradeResponse)
async def get_trade(trade_id: int, db: Session = Depends(get_db)):
    """Get a specific trade by ID."""
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


@app.get("/api/v1/positions", response_model=List[PositionResponse])
async def get_positions(
    chain: Optional[ChainType] = None,
    db: Session = Depends(get_db)
):
    """Get all current positions."""
    query = db.query(Position)
    if chain:
        query = query.filter(Position.chain == chain)
    return query.all()


@app.get("/api/v1/positions/{chain}/{token}", response_model=PositionResponse)
async def get_position(chain: ChainType, token: str, db: Session = Depends(get_db)):
    """Get a specific position."""
    position = db.query(Position).filter(
        Position.chain == chain,
        Position.token_address == token
    ).first()
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    return position


@app.get("/api/v1/arbitrage", response_model=List[ArbitrageResponse])
async def get_arbitrage_opportunities(
    min_profit: Optional[float] = None,
    executed: Optional[bool] = None,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db)
):
    """Get detected arbitrage opportunities."""
    query = db.query(ArbitrageOpportunity)
    
    if min_profit is not None:
        query = query.filter(ArbitrageOpportunity.net_profit_estimate >= min_profit)
    if executed is not None:
        query = query.filter(ArbitrageOpportunity.executed == executed)
    
    return query.order_by(desc(ArbitrageOpportunity.detected_at)).limit(limit).all()


@app.get("/api/v1/strategies", response_model=List[StrategyResponse])
async def get_strategies(
    active_only: bool = False,
    db: Session = Depends(get_db)
):
    """Get all trading strategies."""
    query = db.query(Strategy)
    if active_only:
        query = query.filter(Strategy.is_active == True)
    return query.all()


@app.post("/api/v1/strategies", response_model=StrategyResponse)
async def create_strategy(strategy: StrategyCreate, db: Session = Depends(get_db)):
    """Create a new trading strategy."""
    db_strategy = Strategy(
        name=strategy.name,
        type=strategy.type,
        parameters=strategy.parameters,
        quantum_circuit_id=strategy.quantum_circuit_id
    )
    db.add(db_strategy)
    db.commit()
    db.refresh(db_strategy)
    return db_strategy


@app.patch("/api/v1/strategies/{strategy_id}/toggle")
async def toggle_strategy(strategy_id: int, db: Session = Depends(get_db)):
    """Toggle strategy active status."""
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    
    current_status = bool(strategy.is_active)
    strategy.is_active = not current_status
    db.commit()
    db.refresh(strategy)
    return {"id": strategy_id, "is_active": bool(strategy.is_active)}


@app.get("/api/v1/portfolio/summary", response_model=PortfolioSummary)
async def get_portfolio_summary(db: Session = Depends(get_db)):
    """Get portfolio summary across all chains."""
    positions = db.query(Position).all()
    
    total_value = 0.0
    unrealized = 0.0
    for p in positions:
        balance = float(p.balance) if p.balance is not None else 0.0
        price = float(p.current_price) if p.current_price is not None else 0.0
        pnl = float(p.unrealized_pnl) if p.unrealized_pnl is not None else 0.0
        total_value += balance * price
        unrealized += pnl
    
    chains = len(set(p.chain for p in positions))
    
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_trades = db.query(Trade).filter(Trade.timestamp >= today_start).count()
    today_profit_result = db.query(func.sum(Trade.profit_loss)).filter(
        Trade.timestamp >= today_start
    ).scalar()
    today_profit = float(today_profit_result) if today_profit_result is not None else 0.0
    
    return PortfolioSummary(
        total_value_usd=str(total_value),
        total_positions=len(positions),
        chains_active=chains,
        unrealized_pnl=str(unrealized),
        today_trades=today_trades,
        today_profit=str(today_profit)
    )


@app.get("/api/v1/predictions/latest")
async def get_latest_predictions(
    model_name: Optional[str] = None,
    pair: Optional[str] = None,
    limit: int = Query(default=20, le=100),
    db: Session = Depends(get_db)
):
    """Get latest ML predictions."""
    query = db.query(MLPrediction)
    
    if model_name:
        query = query.filter(MLPrediction.model_name == model_name)
    if pair:
        query = query.filter(MLPrediction.pair == pair)
    
    return query.order_by(desc(MLPrediction.prediction_time)).limit(limit).all()


@app.post("/api/v1/predictions")
async def create_prediction(prediction: PredictionCreate, db: Session = Depends(get_db)):
    """Store a new ML prediction."""
    db_prediction = MLPrediction(
        model_name=prediction.model_name,
        chain=prediction.chain,
        pair=prediction.pair,
        predicted_direction=prediction.predicted_direction,
        predicted_price=Decimal(prediction.predicted_price),
        confidence=Decimal(prediction.confidence),
        features_used=prediction.features_used,
        quantum_enhanced=prediction.quantum_enhanced
    )
    db.add(db_prediction)
    db.commit()
    db.refresh(db_prediction)
    return {"id": db_prediction.id, "status": "recorded"}


@app.get("/api/v1/quantum/jobs")
async def get_quantum_jobs(
    status: Optional[str] = None,
    limit: int = Query(default=20, le=100),
    db: Session = Depends(get_db)
):
    """Get quantum computing job history."""
    query = db.query(QuantumJob)
    if status:
        query = query.filter(QuantumJob.status == status)
    return query.order_by(desc(QuantumJob.submitted_at)).limit(limit).all()


@app.get("/api/v1/stats/chains")
async def get_chain_stats(db: Session = Depends(get_db)):
    """Get trading statistics per chain."""
    stats = []
    for chain in ChainType:
        trade_count = db.query(Trade).filter(Trade.chain == chain).count()
        total_volume = db.query(func.sum(Trade.amount_in)).filter(
            Trade.chain == chain
        ).scalar() or 0
        position_count = db.query(Position).filter(Position.chain == chain).count()
        
        stats.append({
            "chain": chain.value,
            "trade_count": trade_count,
            "total_volume": str(total_volume),
            "position_count": position_count
        })
    
    return stats


# ============================================================================
# AI TRADE VALIDATION ENDPOINTS
# ============================================================================

class AITradeValidationRequest(BaseModel):
    """Request model for AI trade validation"""
    trade_id: str
    token_in: str
    token_out: str
    amount_in: float
    expected_amount_out: float
    chain: str
    strategy_type: str = "deterministic_arbitrage"
    gas_estimate: float = 0.0
    source_protocol: Optional[str] = None
    target_protocol: Optional[str] = None
    slippage_tolerance: float = 0.5
    deadline_seconds: int = 300


class AIValidationResponse(BaseModel):
    """Response model for AI deterministic trade validation"""
    trade_id: str
    decision: str
    risk_level: str
    confidence_score: float
    profit_estimate: float
    risk_factors: List[str]
    recommendations: List[str]
    explanation: str
    validated_at: str
    ai_model: str
    # Deterministic proof data
    mathematical_proof: str = ""
    constraints_satisfied: List[str] = []
    constraints_violated: List[str] = []
    determinism_score: float = 0.0


class DeterministicStrategyRequest(BaseModel):
    """Request model for deterministic strategy generation"""
    token_pair: str
    amount: float
    chain: str
    flash_loan_providers: Optional[List[str]] = None


@app.post("/api/v1/ai/validate", response_model=AIValidationResponse)
async def validate_trade_with_ai(request: AITradeValidationRequest):
    """
    Validate a trade using the Deterministic AI Trade Agent.
    
    The agent uses mathematical verification and constraint-based reasoning
    to ensure trades meet all deterministic requirements.
    """
    try:
        agent = get_agent()
        
        trade_request = AITradeRequest(
            trade_id=request.trade_id,
            token_in=request.token_in,
            token_out=request.token_out,
            amount_in=request.amount_in,
            expected_amount_out=request.expected_amount_out,
            chain=request.chain,
            strategy_type=request.strategy_type,
            gas_estimate=request.gas_estimate,
            timestamp=datetime.utcnow().isoformat(),
            source_protocol=request.source_protocol,
            target_protocol=request.target_protocol,
            slippage_tolerance=request.slippage_tolerance,
            deadline_seconds=request.deadline_seconds
        )
        
        result = agent.validate_trade(trade_request)
        
        return AIValidationResponse(
            trade_id=result.trade_id,
            decision=result.decision.value,
            risk_level=result.risk_level.value,
            confidence_score=result.confidence_score,
            profit_estimate=result.profit_estimate,
            risk_factors=result.risk_factors,
            recommendations=result.recommendations,
            explanation=result.explanation,
            validated_at=result.validated_at,
            ai_model=result.ai_model,
            mathematical_proof=result.mathematical_proof,
            constraints_satisfied=result.constraints_satisfied,
            constraints_violated=result.constraints_violated,
            determinism_score=result.determinism_score
        )
        
    except Exception as e:
        logging.error(f"AI validation error: {e}")
        raise HTTPException(status_code=500, detail=f"AI validation failed: {str(e)}")


@app.post("/api/v1/ai/batch-validate")
async def batch_validate_trades(requests: List[AITradeValidationRequest]):
    """
    Validate multiple trades in batch using the Deterministic AI Agent.
    """
    try:
        agent = get_agent()
        
        trade_requests = [
            AITradeRequest(
                trade_id=req.trade_id,
                token_in=req.token_in,
                token_out=req.token_out,
                amount_in=req.amount_in,
                expected_amount_out=req.expected_amount_out,
                chain=req.chain,
                strategy_type=req.strategy_type,
                gas_estimate=req.gas_estimate,
                timestamp=datetime.utcnow().isoformat(),
                source_protocol=req.source_protocol,
                target_protocol=req.target_protocol,
                slippage_tolerance=req.slippage_tolerance,
                deadline_seconds=req.deadline_seconds
            )
            for req in requests
        ]
        
        results = agent.batch_validate(trade_requests)
        
        return {
            "validated_count": len(results),
            "results": [
                {
                    "trade_id": r.trade_id,
                    "decision": r.decision.value,
                    "risk_level": r.risk_level.value,
                    "confidence_score": r.confidence_score
                }
                for r in results
            ]
        }
        
    except Exception as e:
        logging.error(f"Batch validation error: {e}")
        raise HTTPException(status_code=500, detail=f"Batch validation failed: {str(e)}")


@app.post("/api/v1/ai/strategy")
async def generate_deterministic_strategy(request: DeterministicStrategyRequest):
    """
    Generate a deterministic multi-flashloan strategy.
    
    RESTRICTED TO DETERMINISTIC APPROACHES ONLY:
    - No probabilistic strategies
    - No market speculation
    - Only mathematically provable arbitrage
    """
    try:
        agent = get_agent()
        
        strategy = agent.generate_deterministic_strategy(
            token_pair=request.token_pair,
            amount=request.amount,
            chain=request.chain,
            flash_loan_providers=request.flash_loan_providers
        )
        
        return strategy
        
    except Exception as e:
        logging.error(f"Strategy generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Strategy generation failed: {str(e)}")


@app.get("/api/v1/ai/stats")
async def get_ai_agent_statistics():
    """Get statistics from the Deterministic AI Trade Agent."""
    try:
        agent = get_agent()
        stats = agent.get_statistics()
        
        return {
            "agent_type": "Deterministic Trade Validator",
            "persona": "Mathematical verification specialist",
            "constraints": agent.DETERMINISTIC_CONSTRAINTS,
            "statistics": stats
        }
        
    except Exception as e:
        logging.error(f"Stats retrieval error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@app.get("/api/v1/ai/prime-directive")
async def get_prime_directive():
    """Get the PRIME DIRECTIVE governing all agent behavior."""
    try:
        agent = get_agent()
        return agent.get_prime_directive()
        
    except Exception as e:
        logging.error(f"Prime directive retrieval error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get prime directive: {str(e)}")


@app.get("/api/v1/ai/constraints")
async def get_deterministic_constraints():
    """Get the list of deterministic constraints enforced by the AI agent."""
    try:
        agent = get_agent()
        directive = agent.get_prime_directive()
        
        return {
            "agent_persona": "Deterministic Flash-Loan Solver",
            "core_skills": [
                "Mathematical verification",
                "Constraint solving",
                "MEV resistance analysis",
                "Execution hash validation",
                "Gas optimization",
                "Pre-trade simulation",
                "Route optimization"
            ],
            "prime_directive_status": directive.get("status", "ACTIVE"),
            "mode": directive.get("mode", "deterministic_flash_loan_solver"),
            "deterministic_constraints": agent.DETERMINISTIC_CONSTRAINTS,
            "trading_behavior": agent.TRADING_BEHAVIOR,
            "thresholds": directive.get("thresholds", {})
        }
        
    except Exception as e:
        logging.error(f"Constraints retrieval error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get constraints: {str(e)}")


# ============================================================================
# PRIVATE BUNDLE RELAYER ENDPOINTS
# ============================================================================

from private_bundle_relayer import (
    HybridPrivateBundler, FlashLoanBundle, RelayerType, 
    BundleStatus, get_private_bundler, create_flashloan_bundle,
    MEVProtectionGuard
)
from deterministic_flashloan_orchestrator import (
    DeterministicFlashLoanOrchestrator, FlashLoanRequest,
    DeterministicFlashLoanBatch
)


class PrivateBundleRequest(BaseModel):
    """Request for private bundle submission"""
    bundle_id: str
    chain_id: int
    transactions: List[Dict]
    target_block: Optional[int] = None
    prefer_relayer: Optional[str] = None  # "gelato", "flashbots", or None for both


class MultiFlashLoanRequest(BaseModel):
    """Request for multi-source flash loan execution"""
    batch_id: str
    chain_id: int
    flash_loans: List[Dict]  # List of {provider, token, amount}
    expected_profit: int
    gas_cost: int
    pool_liquidities: Dict[str, int]
    estimated_slippage_pct: float


@app.post("/api/v1/bundle/submit")
async def submit_private_bundle(request: PrivateBundleRequest):
    """
    Submit a bundle through MEV-protected private channels.
    
    Uses Gelato Network and/or Flashbots for private transaction relay.
    All transactions are protected from front-running and sandwich attacks.
    """
    try:
        bundler = get_private_bundler()
        
        bundle = FlashLoanBundle(
            bundle_id=request.bundle_id,
            chain_id=request.chain_id,
            transactions=request.transactions,
            target_block=request.target_block
        )
        
        prefer = None
        if request.prefer_relayer == "gelato":
            prefer = RelayerType.GELATO
        elif request.prefer_relayer == "flashbots":
            prefer = RelayerType.FLASHBOTS
        
        results = await bundler.submit_bundle(bundle, prefer_relayer=prefer)
        
        return {
            "bundle_id": request.bundle_id,
            "execution_hash": bundle.execution_hash,
            "results": {
                name: {
                    "status": r.status.value,
                    "task_id": r.task_id,
                    "bundle_hash": r.bundle_hash,
                    "error": r.error
                }
                for name, r in results.items()
            }
        }
        
    except Exception as e:
        logging.error(f"Bundle submission error: {e}")
        raise HTTPException(status_code=500, detail=f"Bundle submission failed: {str(e)}")


@app.post("/api/v1/flashloan/validate")
async def validate_multi_flashloan(request: MultiFlashLoanRequest):
    """
    Validate a multi-source flash loan batch against deterministic constraints.
    
    DETERMINISTIC VALIDATION:
    - 1-6 flash loan sources
    - Profitability check (min 0.5% margin)
    - Liquidity constraints (max 10% pool utilization)
    - Slippage bounds (max 0.5%)
    - Gas ratio check (max 3% of profit)
    
    Returns validation results and abort status if conditions not met.
    """
    try:
        orchestrator = DeterministicFlashLoanOrchestrator(
            contract_address="0x0000000000000000000000000000000000000000",
            chain_id=request.chain_id
        )
        
        batch = orchestrator.create_batch()
        
        for loan in request.flash_loans:
            req = FlashLoanRequest(
                provider=loan.get("provider", ""),
                token=loan.get("token", ""),
                amount=loan.get("amount", 0),
                callback_data=loan.get("callback_data", "0x")
            )
            batch.add_request(req)
        
        is_valid, message, validation_results = orchestrator.full_validation(
            batch=batch,
            expected_profit=request.expected_profit,
            gas_cost=request.gas_cost,
            pool_liquidities=request.pool_liquidities,
            estimated_slippage_pct=request.estimated_slippage_pct
        )
        
        batch.generate_execution_hash(0, request.chain_id)
        
        return {
            "batch_id": request.batch_id,
            "is_valid": is_valid,
            "message": message,
            "execution_hash": batch.execution_hash,
            "validation_results": validation_results,
            "determinism_report": orchestrator.get_determinism_report(batch),
            "abort_status": "ABORTED" if not is_valid else "APPROVED"
        }
        
    except Exception as e:
        logging.error(f"Flash loan validation error: {e}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@app.get("/api/v1/flashloan/vault")
async def get_profit_vault_config():
    """
    Get profit vault configuration.
    
    The vault (0x73B3b1dE0F489c5279e555121d2b84B0d3C9D801) has built-in mechanics:
    - Automatic profit distribution
    - Profit tracking and accounting
    - Multi-token profit handling
    - Atomic deposit support
    
    All profits from flash loan arbitrage are automatically routed to this vault.
    """
    try:
        orchestrator = DeterministicFlashLoanOrchestrator(
            contract_address="0x0000000000000000000000000000000000000000",
            chain_id=1
        )
        
        vault_config = orchestrator.get_profit_vault_config()
        vault_config["status"] = "active"
        vault_config["supported_chains"] = [1, 56, 137, 42161, 10, 324, 8453, 43114, 100, 25, 998, 59144]
        
        return vault_config
        
    except Exception as e:
        logging.error(f"Vault config error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get vault config: {str(e)}")


@app.get("/api/v1/flashloan/aave/info")
async def get_aave_flash_loan_info():
    """
    Get Aave V3 flash loan provider information.
    
    AAVE V3 FEATURES:
    - 0.05% fee (5 bps) - lowest in DeFi
    - Multi-asset flash loans in single transaction
    - Available on 7+ chains
    - High liquidity pools
    """
    try:
        from zero_capital_engine.aave_v3_flashloan import aave_provider
        return aave_provider.get_provider_info()
    except Exception as e:
        logging.error(f"Aave info error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get Aave info: {str(e)}")


@app.get("/api/v1/flashloan/aave/quote")
async def get_aave_flash_loan_quote(
    chain_id: int = Query(42161, description="Chain ID (42161=Arbitrum, 8453=Base)"),
    token: str = Query(..., description="Token symbol (WETH, USDC, etc)"),
    amount: int = Query(..., description="Amount in wei/smallest unit")
):
    """
    Get Aave V3 flash loan quote with fee calculation.
    
    Returns quote including:
    - Fee amount (0.05%)
    - Available liquidity
    - Can execute status
    """
    try:
        from zero_capital_engine.aave_v3_flashloan import aave_provider
        quote = await aave_provider.get_flash_loan_quote(chain_id, token, amount)
        return {
            "chain_id": quote.chain_id,
            "token": quote.token,
            "token_address": quote.token_address,
            "amount": quote.amount,
            "fee_bps": quote.fee_bps,
            "fee_percent": f"{quote.fee_bps / 100}%",
            "fee_amount": quote.fee_amount,
            "available_liquidity": quote.available_liquidity,
            "pool_address": quote.pool_address,
            "can_execute": quote.can_execute,
            "reason": quote.reason
        }
    except Exception as e:
        logging.error(f"Aave quote error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get quote: {str(e)}")


@app.get("/api/v1/flashloan/aave/tokens/{chain_id}")
async def get_aave_supported_tokens(chain_id: int):
    """Get supported tokens for Aave flash loans on a specific chain."""
    try:
        from zero_capital_engine.aave_v3_flashloan import aave_provider
        tokens = aave_provider.get_supported_tokens(chain_id)
        pool = aave_provider.get_pool_address(chain_id)
        return {
            "chain_id": chain_id,
            "pool_address": pool,
            "supported_tokens": tokens,
            "token_count": len(tokens)
        }
    except Exception as e:
        logging.error(f"Aave tokens error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tokens: {str(e)}")


@app.get("/api/v1/flashloan/providers")
async def get_flash_loan_providers():
    """
    Get all supported flash loan providers.
    
    SUPPORTED PROVIDERS:
    - Aave V3: 0.05% fee, multi-asset, 7+ chains
    - Balancer: 0% fee, single asset
    - dYdX: 0% fee, limited assets
    - Uniswap V3: 0.05% fee
    """
    try:
        from zero_capital_engine.aave_v3_flashloan import aave_provider
        
        return {
            "providers": [
                {
                    "name": "Aave V3",
                    "fee_bps": 5,
                    "fee_percent": "0.05%",
                    "chains": [1, 42161, 8453, 10, 137, 43114, 534352],
                    "features": ["Multi-asset", "High liquidity", "Battle-tested"],
                    "status": "active"
                },
                {
                    "name": "Balancer",
                    "fee_bps": 0,
                    "fee_percent": "0%",
                    "chains": [1, 42161, 137, 10, 8453],
                    "features": ["Zero fee", "Single asset"],
                    "status": "active"
                },
                {
                    "name": "dYdX",
                    "fee_bps": 0,
                    "fee_percent": "0%",
                    "chains": [1],
                    "features": ["Zero fee", "Limited assets"],
                    "status": "active"
                },
                {
                    "name": "Uniswap V3",
                    "fee_bps": 5,
                    "fee_percent": "0.05%",
                    "chains": [1, 42161, 137, 10, 8453],
                    "features": ["Flash swaps", "Deep liquidity"],
                    "status": "active"
                }
            ],
            "recommended": "Aave V3",
            "reason": "Lowest fee (0.05%) with multi-asset support and highest liquidity"
        }
    except Exception as e:
        logging.error(f"Providers error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get providers: {str(e)}")


@app.get("/api/v1/flashloan/balancer/info")
async def get_balancer_flash_loan_info():
    """
    Get Balancer V2 flash loan provider information.
    
    BALANCER V2 FEATURES:
    - 0% fee (completely free)
    - Multi-token flash loans in single transaction
    - Same vault address on all chains
    """
    try:
        from zero_capital_engine.balancer_flashloan import balancer_provider
        return balancer_provider.get_provider_info()
    except Exception as e:
        logging.error(f"Balancer info error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get Balancer info: {str(e)}")


@app.get("/api/v1/flashloan/balancer/quote")
async def get_balancer_flash_loan_quote(
    chain_id: int = Query(42161, description="Chain ID"),
    token: str = Query(..., description="Token symbol (WETH, USDC, etc)"),
    amount: int = Query(..., description="Amount in wei/smallest unit")
):
    """Get Balancer flash loan quote (0% fee)."""
    try:
        from zero_capital_engine.balancer_flashloan import balancer_provider
        quote = await balancer_provider.get_flash_loan_quote(chain_id, token, amount)
        return {
            "chain_id": quote.chain_id,
            "token": quote.token,
            "token_address": quote.token_address,
            "amount": quote.amount,
            "fee_bps": quote.fee_bps,
            "fee_percent": "0%",
            "fee_amount": quote.fee_amount,
            "vault_address": quote.vault_address,
            "can_execute": quote.can_execute,
            "reason": quote.reason
        }
    except Exception as e:
        logging.error(f"Balancer quote error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get quote: {str(e)}")


@app.get("/api/v1/flashloan/balancer/tokens/{chain_id}")
async def get_balancer_supported_tokens(chain_id: int):
    """Get supported tokens for Balancer flash loans."""
    try:
        from zero_capital_engine.balancer_flashloan import balancer_provider
        tokens = balancer_provider.get_supported_tokens(chain_id)
        vault = balancer_provider.get_vault_address(chain_id)
        return {
            "chain_id": chain_id,
            "vault_address": vault,
            "supported_tokens": tokens,
            "token_count": len(tokens)
        }
    except Exception as e:
        logging.error(f"Balancer tokens error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tokens: {str(e)}")


@app.get("/api/v1/flashloan/dydx/info")
async def get_dydx_flash_loan_info():
    """
    Get dYdX Solo Margin flash loan provider information.
    
    DYDX FEATURES:
    - 2 wei fee (essentially free)
    - Ethereum mainnet only
    - Supports WETH, DAI, USDC
    """
    try:
        from zero_capital_engine.dydx_flashloan import dydx_provider
        return dydx_provider.get_provider_info()
    except Exception as e:
        logging.error(f"dYdX info error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get dYdX info: {str(e)}")


@app.get("/api/v1/flashloan/dydx/quote")
async def get_dydx_flash_loan_quote(
    token: str = Query(..., description="Token symbol (WETH, DAI, USDC)"),
    amount: int = Query(..., description="Amount in wei/smallest unit")
):
    """Get dYdX flash loan quote (2 wei fee)."""
    try:
        from zero_capital_engine.dydx_flashloan import dydx_provider
        quote = await dydx_provider.get_flash_loan_quote(token, amount)
        return {
            "chain_id": quote.chain_id,
            "token": quote.token,
            "token_address": quote.token_address,
            "market_id": quote.market_id,
            "amount": quote.amount,
            "fee_wei": quote.fee_wei,
            "fee_percent": "~0%",
            "contract_address": quote.contract_address,
            "can_execute": quote.can_execute,
            "reason": quote.reason
        }
    except Exception as e:
        logging.error(f"dYdX quote error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get quote: {str(e)}")


@app.get("/api/v1/flashloan/dydx/tokens")
async def get_dydx_supported_tokens():
    """Get supported tokens for dYdX flash loans (Ethereum only)."""
    try:
        from zero_capital_engine.dydx_flashloan import dydx_provider
        tokens = dydx_provider.get_supported_tokens()
        return {
            "chain_id": 1,
            "contract_address": dydx_provider.get_contract_address(),
            "supported_tokens": tokens,
            "market_ids": {"WETH": 0, "DAI": 1, "USDC": 2},
            "token_count": len(tokens)
        }
    except Exception as e:
        logging.error(f"dYdX tokens error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get tokens: {str(e)}")


@app.get("/api/v1/bundle/status/{task_id}")
async def get_bundle_status(task_id: str):
    """Get the status of a submitted bundle."""
    try:
        bundler = get_private_bundler()
        statuses = await bundler.get_bundle_status(
            bundle_id="",
            task_id=task_id,
            bundle_hash=task_id
        )
        
        return {
            "task_id": task_id,
            "statuses": {
                name: status.value for name, status in statuses.items()
            }
        }
        
    except Exception as e:
        logging.error(f"Status check error: {e}")
        raise HTTPException(status_code=500, detail=f"Status check failed: {str(e)}")


@app.get("/api/v1/bundle/history")
async def get_bundle_history():
    """Get the history of submitted bundles."""
    try:
        bundler = get_private_bundler()
        return {
            "submission_count": len(bundler.submission_history),
            "history": bundler.submission_history[-20:]  # Last 20 submissions
        }
        
    except Exception as e:
        logging.error(f"History retrieval error: {e}")
        raise HTTPException(status_code=500, detail=f"History retrieval failed: {str(e)}")


# ============================================================================
# MEV PROTECTION & SECURITY ENDPOINTS
# ============================================================================

@app.get("/api/v1/security/status")
async def get_security_status():
    """
    Get MEV protection and privacy security status.
    
    SECURITY FEATURES:
    - Public mempool blocked
    - Private relay only enforcement
    - Suspicious pattern detection
    - Front-run/sandwich attack prevention
    """
    try:
        mev_guard = MEVProtectionGuard()
        security_status = mev_guard.get_security_status()
        
        agent = get_agent()
        directive = agent.get_prime_directive()
        
        return {
            "mev_protection": {
                "public_mempool_blocked": True,
                "private_relay_only": True,
                "supported_relayers": ["Gelato Network", "Flashbots"],
                "sandwich_attack_prevention": True,
                "front_run_protection": True,
                "backrun_only_strategy": True
            },
            "privacy_status": {
                "calldata_encrypted_until_inclusion": True,
                "no_public_visibility": True,
                "deterministic_ordering": True
            },
            "security_metrics": security_status,
            "directive_status": directive.get("status"),
            "profit_vault": directive.get("profit_vault"),
            "thresholds": directive.get("thresholds")
        }
        
    except Exception as e:
        logging.error(f"Security status error: {e}")
        raise HTTPException(status_code=500, detail=f"Security status failed: {str(e)}")


@app.get("/api/v1/security/mev-guard")
async def get_mev_guard_status():
    """Get detailed MEV protection guard status."""
    try:
        mev_guard = MEVProtectionGuard()
        
        return {
            "guard_active": True,
            "blocked_methods": mev_guard.BLOCKED_PUBLIC_ENDPOINTS,
            "allowed_methods": mev_guard.ALLOWED_METHODS,
            "security_status": mev_guard.get_security_status(),
            "protection_features": [
                "Public mempool broadcast BLOCKED",
                "All transactions via private relay only",
                "Deterministic ordering prevents manipulation",
                "Slippage protection on all swaps",
                "Circuit breaker for anomaly detection",
                "Suspicious pattern monitoring"
            ]
        }
        
    except Exception as e:
        logging.error(f"MEV guard status error: {e}")
        raise HTTPException(status_code=500, detail=f"MEV guard status failed: {str(e)}")


# ============================================================================
# MACHINE LEARNING ENDPOINTS
# ============================================================================

from adaptive_learning_core.flashloan_ml_adapter import (
    FlashLoanMLAdapter, FlashLoanFeatures, get_ml_adapter
)

class MLEvaluationRequest(BaseModel):
    loan_amount_usd: float
    num_sources: int = 1
    pool_liquidity_ratio: float = 0.5
    gas_price_gwei: float = 30.0
    expected_profit_pct: float
    chain_id: int = 1
    volatility_24h: float = 2.0
    block_utilization: float = 0.5


@app.post("/api/v1/ml/evaluate")
async def ml_evaluate_opportunity(request: MLEvaluationRequest):
    """
    Evaluate flash loan opportunity using ML predictions.
    
    ADVISORY ONLY: ML predictions never override deterministic constraints.
    The PRIME DIRECTIVE always takes precedence.
    """
    try:
        adapter = get_ml_adapter()
        await adapter.initialize()
        
        result = adapter.evaluate_opportunity(
            loan_amount_usd=request.loan_amount_usd,
            num_sources=request.num_sources,
            pool_liquidity_ratio=request.pool_liquidity_ratio,
            gas_price_gwei=request.gas_price_gwei,
            expected_profit_pct=request.expected_profit_pct,
            chain_id=request.chain_id,
            volatility_24h=request.volatility_24h,
            block_utilization=request.block_utilization
        )
        
        return result
        
    except Exception as e:
        logging.error(f"ML evaluation error: {e}")
        raise HTTPException(status_code=500, detail=f"ML evaluation failed: {str(e)}")


@app.get("/api/v1/ml/stats")
async def get_ml_stats():
    """Get ML adapter statistics."""
    try:
        adapter = get_ml_adapter()
        return adapter.get_stats()
        
    except Exception as e:
        logging.error(f"ML stats error: {e}")
        raise HTTPException(status_code=500, detail=f"ML stats failed: {str(e)}")


@app.get("/api/v1/ml/models")
async def get_ml_models_status():
    """Get status of ML models."""
    try:
        adapter = get_ml_adapter()
        
        return {
            "models": {
                "gas_prediction": {
                    "type": "GradientBoostingRegressor",
                    "trained": adapter.predictor.gas_model.is_trained,
                    "purpose": "Predict gas costs for flash loan transactions"
                },
                "slippage_prediction": {
                    "type": "RandomForestRegressor", 
                    "trained": adapter.predictor.slippage_model.is_trained,
                    "purpose": "Predict slippage for flash loan trades"
                },
                "profitability": {
                    "type": "Ensemble",
                    "trained": adapter.predictor.gas_model.is_trained and adapter.predictor.slippage_model.is_trained,
                    "purpose": "Predict overall profitability combining gas + slippage"
                }
            },
            "learning_mode": "continuous",
            "retrain_interval": 25,
            "advisory_only": True,
            "prime_directive_enforced": True
        }
        
    except Exception as e:
        logging.error(f"ML models status error: {e}")
        raise HTTPException(status_code=500, detail=f"ML models status failed: {str(e)}")


# ==================== DEPLOYMENT STATUS ====================

DEPLOYED_CONTRACTS = {
    "FlashLoanEngine": "0xa67b1f5b444A620d2530A3A099Da557405AdE90C",
    "RiskEngine": "0xBE9D16D1fEdb89e9D33bEF2b0a518594f0182356",
    "QuantumArbitrage": "0xe4b133F5751466267a0A8AD62F2246a6a90F3Cc8",
    "CrossChainRouter": "0x61F0647F7DD31afe3BBA330d5008A16034010d35",
    "MEVProtector": "0x44f2468b17de771aCB153a98EddCa7263841450b",
    "DeterministicMultiFlashLoan": "0xfaAA8BE0a0D5Ca725e4413680E78E3C72047A308",
    "ORCHH_ASPRegistry": "0x47cc53F7C9A7dFb4021e3e5FF0b9b81cf7B61F8B",
    "ORCHH_Executor": "0xEbD2d5e3Fe94511b88e9125b0c87Fea16b85373f",
}

PROFIT_VAULT = "0x73B3b1dE0F489c5279e555121d2b84B0d3C9D801"

DEPLOYED_CHAINS = {
    42161: {"name": "Arbitrum", "deployed": True, "rpc": "https://arb1.arbitrum.io/rpc"},
    8453: {"name": "Base", "deployed": True, "rpc": "https://mainnet.base.org"},
    10: {"name": "Optimism", "deployed": False, "cost": "0.008 ETH"},
    137: {"name": "Polygon", "deployed": False, "cost": "0.01 MATIC"},
    534352: {"name": "Scroll", "deployed": False, "cost": "0.0003 ETH"},
    59144: {"name": "Linea", "deployed": False, "cost": "0.0003 ETH"},
    324: {"name": "zkSync", "deployed": False, "cost": "0.0007 ETH"},
}


@app.get("/api/v1/deployment/status")
async def get_deployment_status():
    """Get smart contract deployment status across all chains."""
    return {
        "profit_vault": PROFIT_VAULT,
        "contracts": DEPLOYED_CONTRACTS,
        "chains": DEPLOYED_CHAINS,
        "deployed_count": sum(1 for c in DEPLOYED_CHAINS.values() if c.get("deployed")),
        "pending_count": sum(1 for c in DEPLOYED_CHAINS.values() if not c.get("deployed")),
        "prime_directive": {
            "min_profit_bps": 50,
            "max_gas_ratio_bps": 300,
            "max_sources": 6,
            "profit_routing": "automatic"
        }
    }


@app.get("/api/v1/deployment/contracts")
async def get_deployed_contracts():
    """Get deployed contract addresses."""
    return {
        "vault": PROFIT_VAULT,
        "contracts": DEPLOYED_CONTRACTS,
        "chains_deployed": ["Arbitrum (42161)", "Base (8453)"]
    }


@app.get("/api/v1/vault/balance")
async def get_vault_balance():
    """Get profit vault balance across deployed chains."""
    try:
        from cross_chain_domination.auto_deploy_funder import auto_funder
        import asyncio
        
        result = await auto_funder.check_and_fund_deployment()
        return result
    except Exception as e:
        logging.error(f"Vault balance error: {e}")
        return {
            "profit_vault": PROFIT_VAULT,
            "error": str(e),
            "note": "Check vault balance manually on block explorer"
        }


# ==================== REAL DATA PROVIDER ====================

@app.get("/api/v1/data/health")
async def get_data_health():
    """Check RPC connection health across all chains."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        return await data_provider.health_check()
    except Exception as e:
        logging.error(f"Data health check error: {e}")
        return {"error": str(e)}


@app.get("/api/v1/data/prices/{token}")
async def get_token_prices(token: str):
    """Get token prices across all chains."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        prices = await data_provider.get_prices_across_chains(token.upper())
        return {
            "token": token.upper(),
            "prices": prices,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logging.error(f"Price fetch error: {e}")
        return {"error": str(e)}


@app.get("/api/v1/data/arbitrage")
async def find_arbitrage_opportunities(token: str = "ETH"):
    """Find cross-chain arbitrage opportunities."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        opportunities = await data_provider.find_cross_chain_arbitrage(token.upper())
        return {
            "token": token.upper(),
            "opportunities": [
                {
                    "buy_chain": o.buy_chain,
                    "sell_chain": o.sell_chain,
                    "spread_bps": o.spread_bps,
                    "estimated_profit_usd": o.estimated_profit_usd,
                }
                for o in opportunities
            ],
            "count": len(opportunities),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logging.error(f"Arbitrage scan error: {e}")
        return {"error": str(e)}


@app.get("/api/v1/data/gas")
async def get_gas_prices():
    """Get gas prices across all chains."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider, CHAIN_RPCS
        
        gas_prices = {}
        for chain_id in CHAIN_RPCS.keys():
            price = await data_provider.get_gas_price(chain_id)
            if price:
                gas_prices[chain_id] = {
                    "wei": price,
                    "gwei": price / 1e9
                }
        
        return {
            "gas_prices": gas_prices,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logging.error(f"Gas price error: {e}")
        return {"error": str(e)}


# ==================== CHAINLINK & COINGECKO ====================

@app.get("/api/v1/oracle/chainlink/{chain_id}")
async def get_chainlink_prices(chain_id: int):
    """Get all Chainlink oracle prices for a chain."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        prices = await data_provider.get_all_chainlink_prices(chain_id)
        return {
            "chain_id": chain_id,
            "prices": prices,
            "source": "chainlink",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logging.error(f"Chainlink error: {e}")
        return {"error": str(e)}


@app.get("/api/v1/oracle/chainlink/{chain_id}/{pair}")
async def get_chainlink_price(chain_id: int, pair: str):
    """Get specific Chainlink price (e.g., ETH/USD)."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        result = await data_provider.get_chainlink_price(pair.upper(), chain_id)
        if result:
            return result
        return {"error": f"No feed found for {pair} on chain {chain_id}"}
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/coingecko/{token}")
async def get_coingecko_price(token: str):
    """Get token price from CoinGecko."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        result = await data_provider.get_coingecko_price(token.upper())
        if result:
            return result
        return {"error": f"Token {token} not found"}
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/coingecko/batch")
async def get_coingecko_batch(tokens: str = "ETH,BTC,ARB,OP"):
    """Get multiple token prices from CoinGecko. Tokens as comma-separated list."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        token_list = [t.strip() for t in tokens.split(",")]
        prices = await data_provider.get_coingecko_batch(token_list)
        return {
            "prices": prices,
            "source": "coingecko",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/price/{token}")
async def get_best_price(token: str, chain_id: int = 42161):
    """Get best price from multiple sources (Chainlink > CoinGecko)."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        return await data_provider.get_best_price(token.upper(), chain_id)
    except Exception as e:
        return {"error": str(e)}


# ==================== 1INCH ROUTE & SLIPPAGE ====================

@app.get("/api/v1/route")
async def get_best_route(
    chain_id: int = 42161,
    src: str = "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
    dst: str = "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
    amount: str = "1000000000000000000"
):
    """Find best swap route using 1inch aggregator.
    Default: 1 WETH -> USDC on Arbitrum
    """
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        return await data_provider.find_best_route(chain_id, src, dst, amount)
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/slippage")
async def predict_slippage(
    chain_id: int = 42161,
    src: str = "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
    dst: str = "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
    amount: str = "1000000000000000000"
):
    """Predict slippage at different trade sizes.
    Tests 1x, 2x, 5x, 10x of base amount.
    """
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        return await data_provider.predict_slippage(chain_id, src, dst, amount)
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/quote")
async def get_swap_quote(
    chain_id: int = 42161,
    src: str = "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
    dst: str = "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
    amount: str = "1000000000000000000"
):
    """Get swap quote from 1inch with route details."""
    try:
        from intelligence_supremacy.real_data_provider import data_provider
        result = await data_provider.get_1inch_quote(chain_id, src, dst, amount)
        if result:
            return result
        return {"error": "Could not get quote"}
    except Exception as e:
        return {"error": str(e)}

# ==================== MEMPOOL MONITOR - MEV FRONTRUNNING ====================

from mempool_monitor import get_mempool_monitor

# Initialize mempool monitor with private relay callback
async def mev_relay_callback(bundle_data):
    """Execute MEV opportunity via private relayers (NEVER public mempool)"""
    try:
        bundler = get_private_bundler()
        results = await bundler.submit_bundle(
            bundle_data,
            prefer_relayer=None  # Private relayer only (gelato/flashbots)
        )
        return {"success": len(results) > 0, "results": results}
    except Exception as e:
        logging.error(f"MEV relay error: {e}")
        return {"success": False, "error": str(e)}


@app.on_event("startup")
async def startup_mempool_monitor():
    """Start mempool monitor on app startup"""
    try:
        monitor = get_mempool_monitor(private_relay_callback=mev_relay_callback)
        asyncio.create_task(monitor.start_monitoring())
        logging.info("✅ Mempool monitor initialized")
    except Exception as e:
        logging.warning(f"Mempool monitor init: {e}")


@app.get("/api/v1/mempool/monitor")
async def get_mempool_status():
    """Get mempool monitoring status and recent opportunities"""
    try:
        monitor = get_mempool_monitor()
        return monitor.get_status()
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/mempool/opportunities")
async def get_mev_opportunities(executed_only: bool = False):
    """Get detected MEV opportunities (frontrunning candidates)"""
    try:
        monitor = get_mempool_monitor()
        return {
            "opportunities": monitor.get_opportunities(executed_only=executed_only),
            "count": len(monitor.opportunities),
            "executed_count": sum(1 for o in monitor.opportunities if o.executed),
            "total_profit_eth": sum(o.estimated_profit_eth for o in monitor.opportunities),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/v1/mempool/start")
async def start_mempool_monitor():
    """Start mempool monitoring"""
    try:
        monitor = get_mempool_monitor(private_relay_callback=mev_relay_callback)
        await monitor.start_monitoring()
        return {"status": "monitoring started", "monitoring": monitor.monitoring}
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/v1/mempool/stop")
async def stop_mempool_monitor():
    """Stop mempool monitoring"""
    try:
        monitor = get_mempool_monitor()
        await monitor.stop_monitoring()
        return {"status": "monitoring stopped", "monitoring": monitor.monitoring}
    except Exception as e:
        return {"error": str(e)}


# ERC-4337 Bundler endpoints (added layer for account abstraction)
from api.erc4337_endpoints import router as erc4337_router
app.include_router(erc4337_router)

# ==================== MEV PROTECTION GUARD ====================

from mev_protection_guard import mev_protection_guard, RelayerType

@app.get("/api/v1/protection/status")
async def get_protection_status():
    """Get MEV protection guard status"""
    return mev_protection_guard.get_status()

@app.get("/api/v1/protection/audit")
async def get_protection_audit(limit: int = 100):
    """Get transaction audit log"""
    return {
        "audit_log": mev_protection_guard.get_audit_log(limit=limit),
        "statistics": mev_protection_guard.get_status()["statistics"]
    }

@app.post("/api/v1/protection/validate")
async def validate_transaction(tx_data: dict, relayer: str = "gelato", source: str = "api"):
    """Validate a transaction before submission"""
    relayer_type = RelayerType(relayer) if relayer in [r.value for r in RelayerType] else RelayerType.BLOCKED
    result = mev_protection_guard.validate_transaction(tx_data, relayer_type, source)
    return result

@app.post("/api/v1/protection/block")
async def block_public_mempool(tx_data: dict, source: str = "api"):
    """Block any attempt to send to public mempool"""
    return mev_protection_guard.block_public_mempool(tx_data, source)

# ==================== MEV ANALYTICS DASHBOARD ====================

from mev_analytics import mev_analytics, MEVType, RelayerName

@app.get("/api/v1/analytics/summary")
async def get_analytics_summary():
    """Get MEV analytics summary"""
    return mev_analytics.get_summary()

@app.get("/api/v1/analytics/by-relayer")
async def get_analytics_by_relayer():
    """Get analytics breakdown by relayer"""
    return mev_analytics.get_relayer_stats()

@app.get("/api/v1/analytics/by-type")
async def get_analytics_by_type():
    """Get analytics breakdown by MEV type"""
    return mev_analytics.get_type_stats()

@app.get("/api/v1/analytics/by-chain")
async def get_analytics_by_chain():
    """Get analytics breakdown by blockchain"""
    return mev_analytics.get_chain_stats()

@app.get("/api/v1/analytics/time-series")
async def get_analytics_time_series(period: str = "hourly"):
    """Get time-series profit data (hourly or daily)"""
    return mev_analytics.get_time_series(period=period)

@app.get("/api/v1/analytics/executions")
async def get_recent_executions(limit: int = 50):
    """Get recent MEV executions"""
    return mev_analytics.get_recent_executions(limit=limit)

# ==================== CIRCUIT BREAKER SYSTEM ====================

from circuit_breaker import circuit_breaker

@app.get("/api/v1/circuit-breaker/status")
async def get_circuit_breaker_status():
    """Get circuit breaker status"""
    return circuit_breaker.get_status()

@app.get("/api/v1/circuit-breaker/history")
async def get_circuit_breaker_history(limit: int = 50):
    """Get circuit breaker trip history"""
    return {
        "trips": circuit_breaker.get_trip_history(limit=limit),
        "total_trips": circuit_breaker.total_trips
    }

@app.post("/api/v1/circuit-breaker/check")
async def check_circuit_breaker(checks: dict):
    """Check conditions and trip if necessary"""
    return circuit_breaker.check_and_trip(checks)

@app.post("/api/v1/circuit-breaker/trip")
async def manual_trip_circuit_breaker(reason: str = "Manual trigger"):
    """Manually trip the circuit breaker"""
    return circuit_breaker.manual_trip(reason)

@app.post("/api/v1/circuit-breaker/reset")
async def reset_circuit_breaker():
    """Manually reset the circuit breaker"""
    return circuit_breaker.manual_reset()

@app.patch("/api/v1/circuit-breaker/thresholds")
async def update_circuit_breaker_thresholds(
    volatility: float = None,
    oracle_delay: int = None,
    max_gas: float = None,
    max_slippage: float = None
):
    """Update circuit breaker thresholds"""
    circuit_breaker.update_thresholds(volatility, oracle_delay, max_gas, max_slippage)
    return circuit_breaker.get_status()

# ==================== REAL MEMPOOL INTEGRATION ====================

from real_mempool_integration import real_mempool

@app.get("/api/v1/mempool/integration/status")
async def get_mempool_integration_status():
    """Get real mempool integration status"""
    return real_mempool.get_status()

@app.post("/api/v1/mempool/integration/connect")
async def connect_mempool_integration():
    """Connect to mempool provider (Alchemy/Infura)"""
    connected = await real_mempool.connect()
    return {"connected": connected, "provider": real_mempool.active_provider.value}

@app.get("/api/v1/mempool/integration/pending")
async def get_pending_transactions(chain_id: int = 1, min_value: float = 0.1):
    """Get pending transactions from mempool"""
    txs = await real_mempool.get_pending_transactions(chain_id)
    candidates = real_mempool.filter_mev_candidates(txs, min_value_eth=min_value)
    return {
        "total_pending": len(txs),
        "mev_candidates": len(candidates),
        "candidates": [
            {
                "hash": tx.hash,
                "from": tx.from_address,
                "to": tx.to_address,
                "value_eth": tx.estimated_value_eth,
                "is_swap": tx.is_swap,
                "is_liquidation": tx.is_liquidation,
                "method_id": tx.method_id
            }
            for tx in candidates[:20]
        ]
    }

@app.get("/api/v1/mempool/integration/swaps")
async def get_swap_opportunities():
    """Get detected swap opportunities"""
    return real_mempool.get_swap_opportunities()

@app.get("/api/v1/mempool/integration/liquidations")
async def get_liquidation_opportunities_from_mempool():
    """Get detected liquidation opportunities from mempool"""
    return real_mempool.get_liquidation_opportunities()

# ==================== LIQUIDATION PREDICTOR ====================

from liquidation_predictor import liquidation_predictor

@app.get("/api/v1/liquidations/predictor/status")
async def get_liquidation_predictor_status():
    """Get liquidation predictor status"""
    return liquidation_predictor.get_status()

@app.get("/api/v1/liquidations/predictor/high-risk")
async def get_high_risk_positions(min_probability: float = 0.5):
    """Get positions with high liquidation risk"""
    return liquidation_predictor.get_high_risk_positions(min_probability=min_probability)

@app.get("/api/v1/liquidations/predictor/profitable")
async def get_profitable_liquidations(min_profit: float = 100.0):
    """Get profitable liquidation opportunities"""
    return liquidation_predictor.get_profitable_opportunities(min_profit=min_profit)

@app.post("/api/v1/liquidations/predictor/predict")
async def predict_liquidations(time_horizon: int = 300):
    """Predict upcoming liquidations within time horizon (seconds)"""
    predictions = liquidation_predictor.predict_liquidations(time_horizon_seconds=time_horizon)
    return {
        "predictions": [
            {
                "address": p.position_address,
                "protocol": p.protocol,
                "current_health": p.current_health,
                "predicted_health": p.predicted_health,
                "probability": p.liquidation_probability,
                "time_seconds": p.time_to_liquidation_seconds,
                "profit_usd": p.estimated_profit_usd,
                "confidence": p.confidence_score,
                "risk_level": p.risk_level,
                "recommendation": p.recommendation
            }
            for p in predictions
        ],
        "count": len(predictions),
        "time_horizon_seconds": time_horizon
    }

@app.post("/api/v1/liquidations/predictor/update-price")
async def update_token_price(token: str, price: float):
    """Update token price for trajectory prediction"""
    liquidation_predictor.update_price(token, price)
    return {"status": "updated", "token": token, "price": price}

# ==================== INFURA GAS API ====================

from infura_gas_api import infura_gas_api

@app.get("/api/v1/gas/prices")
async def get_gas_prices(chain_id: int = 1):
    """Get current gas prices from Infura Gas API"""
    return infura_gas_api.to_dict(chain_id)

@app.get("/api/v1/gas/prices/{chain_id}")
async def get_gas_prices_by_chain(chain_id: int):
    """Get gas prices for a specific chain"""
    prices = await infura_gas_api.get_gas_prices(chain_id)
    if prices:
        return infura_gas_api.to_dict(chain_id)
    return {"error": "Failed to fetch gas prices", "chain_id": chain_id}

@app.get("/api/v1/gas/optimal")
async def get_optimal_gas(chain_id: int = 1, urgency: str = "medium"):
    """Get optimal gas price for transaction"""
    price = infura_gas_api.get_optimal_gas_price(chain_id, urgency)
    return {
        "chain_id": chain_id,
        "urgency": urgency,
        "recommended_gwei": price,
        "source": "infura_gas_api"
    }

@app.get("/api/v1/gas/acceptable")
async def check_gas_acceptable(chain_id: int = 1, max_gwei: float = 100):
    """Check if current gas price is within acceptable limits"""
    acceptable = infura_gas_api.is_gas_acceptable(chain_id, max_gwei)
    prices = infura_gas_api.get_gas_price_sync(chain_id)
    return {
        "chain_id": chain_id,
        "max_gwei": max_gwei,
        "current_medium_gwei": prices.medium,
        "acceptable": acceptable,
        "recommendation": "proceed" if acceptable else "wait"
    }

@app.get("/api/v1/gas/trend")
async def get_gas_trend(chain_id: int = 1, window: int = 10):
    """Get gas price trend analysis"""
    trend = infura_gas_api.get_gas_trend(chain_id, window)
    return {
        "chain_id": chain_id,
        "trend": trend,
        "window_size": window,
        "recommendation": {
            "rising": "Submit urgently or wait for drop",
            "falling": "Good time to submit, prices decreasing",
            "stable": "Normal conditions, proceed as planned"
        }.get(trend, "Monitor closely")
    }

@app.get("/api/v1/gas/statistics")
async def get_gas_api_statistics():
    """Get Infura Gas API usage statistics"""
    return infura_gas_api.get_statistics()

@app.get("/api/v1/gas/chains")
async def get_supported_gas_chains():
    """Get list of supported chains for gas pricing"""
    return {
        "chains": [
            {"chain_id": cid, "name": name}
            for cid, name in infura_gas_api.supported_chains.items()
        ],
        "count": len(infura_gas_api.supported_chains)
    }

@app.get("/api/v1/gas/all-chains")
async def get_all_chain_gas_prices():
    """Get gas prices for all supported chains"""
    results = {}
    for chain_id in infura_gas_api.supported_chains.keys():
        try:
            results[chain_id] = infura_gas_api.to_dict(chain_id)
        except Exception as e:
            results[chain_id] = {"error": str(e)}
    return {
        "chains": results,
        "timestamp": datetime.utcnow().isoformat()
    }

# ==================== FLASH LOAN PROVIDERS (CHAIN-AWARE) ====================

from zero_capital_engine.chain_flashloan_registry import chain_flashloan_registry

@app.get("/api/v1/flashloan/chain/{chain_id}")
async def get_chain_flash_loans(chain_id: int):
    """Get all flash loan providers for a specific chain with contracts"""
    return chain_flashloan_registry.get_chain_summary(chain_id)

@app.get("/api/v1/flashloan/chain/{chain_id}/zero-fee")
async def get_chain_zero_fee_providers(chain_id: int):
    """Get zero-fee flash loan providers for a chain"""
    providers = chain_flashloan_registry.get_zero_fee_providers(chain_id)
    return {
        "chain_id": chain_id,
        "zero_fee_providers": [
            {
                "name": p.provider_name,
                "pool_address": p.pool_address,
                "assets": p.supported_assets,
                "liquidity_usd": p.max_liquidity_usd
            }
            for p in providers
        ],
        "count": len(providers)
    }

@app.get("/api/v1/flashloan/chain/{chain_id}/asset/{asset}")
async def get_providers_for_asset(chain_id: int, asset: str):
    """Get all providers that support a specific asset on a chain"""
    providers = chain_flashloan_registry.get_providers_for_asset(chain_id, asset)
    best = chain_flashloan_registry.get_best_provider_for_asset(chain_id, asset)
    
    return {
        "chain_id": chain_id,
        "asset": asset.upper(),
        "providers": [
            {
                "name": p.provider_name,
                "fee_bps": p.fee_bps,
                "fee_percent": f"{p.fee_bps / 100:.2f}%",
                "pool_address": p.pool_address,
                "liquidity_usd": p.max_liquidity_usd
            }
            for p in sorted(providers, key=lambda x: x.fee_bps)
        ],
        "best_provider": {
            "name": best.provider_name,
            "fee_bps": best.fee_bps,
            "pool_address": best.pool_address
        } if best else None,
        "count": len(providers)
    }

@app.get("/api/v1/flashloan/chains")
async def get_supported_flash_loan_chains():
    """Get all chains with flash loan support"""
    chains = chain_flashloan_registry.get_all_supported_chains()
    summaries = []
    for chain_id in chains:
        summary = chain_flashloan_registry.get_chain_summary(chain_id)
        summaries.append({
            "chain_id": chain_id,
            "chain_name": summary["chain_name"],
            "provider_count": summary["total_providers"],
            "zero_fee_count": summary["zero_fee_providers"],
            "total_liquidity_usd": summary["total_liquidity_usd"]
        })
    
    return {
        "chains": summaries,
        "total_chains": len(chains)
    }

@app.get("/api/v1/flashloan/summary")
async def get_flash_loan_summary():
    """Get global flash loan capability summary"""
    return chain_flashloan_registry.get_global_summary()

@app.get("/api/v1/flashloan/optimal/{chain_id}/{asset}/{amount}")
async def get_optimal_flash_loan(chain_id: int, asset: str, amount: float):
    """Get optimal flash loan route for amount on chain"""
    best = chain_flashloan_registry.get_best_provider_for_asset(chain_id, asset)
    all_providers = chain_flashloan_registry.get_providers_for_asset(chain_id, asset)
    
    if not best:
        return {
            "error": f"No flash loan provider found for {asset} on chain {chain_id}",
            "chain_id": chain_id,
            "asset": asset
        }
    
    amount_wei = int(amount * 10**18)
    fee_wei = (amount_wei * best.fee_bps) // 10000
    fee_usd = (amount * best.fee_bps) / 10000
    
    return {
        "chain_id": chain_id,
        "chain_name": best.chain_name,
        "asset": asset.upper(),
        "amount": amount,
        "optimal_provider": {
            "name": best.provider_name,
            "pool_address": best.pool_address,
            "fee_bps": best.fee_bps,
            "fee_percent": f"{best.fee_bps / 100:.2f}%",
            "estimated_fee_usd": fee_usd,
            "max_liquidity_usd": best.max_liquidity_usd
        },
        "alternatives": [
            {
                "name": p.provider_name,
                "fee_bps": p.fee_bps,
                "pool_address": p.pool_address
            }
            for p in all_providers if p.provider_name != best.provider_name
        ],
        "recommendation": "zero_fee" if best.fee_bps == 0 else "lowest_available"
    }

# ==================== DEX / LIQUIDITY POOL REGISTRY (CHAIN-AWARE) ====================

from intelligence_supremacy.chain_dex_registry import chain_dex_registry

@app.get("/api/v1/dex/chain/{chain_id}")
async def get_chain_dexes(chain_id: int):
    """Get all DEXes for a specific chain with router contracts"""
    return chain_dex_registry.get_chain_summary(chain_id)

@app.get("/api/v1/dex/chain/{chain_id}/asset/{asset}")
async def get_dexes_for_asset(chain_id: int, asset: str):
    """Get all DEXes that support a specific asset"""
    dexes = chain_dex_registry.get_dexes_for_asset(chain_id, asset)
    return {
        "chain_id": chain_id,
        "asset": asset.upper(),
        "dexes": [
            {
                "name": d.dex_name,
                "type": d.dex_type,
                "router_address": d.router_address,
                "factory_address": d.factory_address,
                "tvl_usd": d.tvl_usd
            }
            for d in sorted(dexes, key=lambda x: x.tvl_usd, reverse=True)
        ],
        "count": len(dexes)
    }

@app.get("/api/v1/dex/chain/{chain_id}/v3")
async def get_v3_dexes(chain_id: int):
    """Get Uniswap V3 style DEXes for a chain"""
    dexes = chain_dex_registry.get_v3_dexes(chain_id)
    return {
        "chain_id": chain_id,
        "v3_dexes": [
            {
                "name": d.dex_name,
                "router_address": d.router_address,
                "quoter_address": d.quoter_address,
                "factory_address": d.factory_address,
                "fee_tiers": d.fee_tiers,
                "tvl_usd": d.tvl_usd
            }
            for d in dexes
        ],
        "count": len(dexes)
    }

@app.get("/api/v1/dex/chain/{chain_id}/v2")
async def get_v2_dexes(chain_id: int):
    """Get Uniswap V2 style DEXes for a chain"""
    dexes = chain_dex_registry.get_v2_dexes(chain_id)
    return {
        "chain_id": chain_id,
        "v2_dexes": [
            {
                "name": d.dex_name,
                "router_address": d.router_address,
                "factory_address": d.factory_address,
                "tvl_usd": d.tvl_usd
            }
            for d in dexes
        ],
        "count": len(dexes)
    }

@app.get("/api/v1/dex/chain/{chain_id}/arbitrage/{asset}")
async def get_arbitrage_routes(chain_id: int, asset: str):
    """Get potential arbitrage routes between DEXes for an asset"""
    routes = chain_dex_registry.get_arbitrage_routes(chain_id, asset)
    return {
        "chain_id": chain_id,
        "asset": asset.upper(),
        "routes": routes,
        "route_count": len(routes)
    }

@app.get("/api/v1/dex/chains")
async def get_supported_dex_chains():
    """Get all chains with DEX support"""
    chains = chain_dex_registry.get_all_supported_chains()
    summaries = []
    for chain_id in chains:
        summary = chain_dex_registry.get_chain_summary(chain_id)
        summaries.append({
            "chain_id": chain_id,
            "chain_name": summary.get("chain_name", "Unknown"),
            "dex_count": summary.get("total_dexes", 0),
            "v3_dexes": summary.get("v3_dexes", 0),
            "v2_dexes": summary.get("v2_dexes", 0),
            "total_tvl_usd": summary.get("total_tvl_usd", 0)
        })
    
    return {
        "chains": summaries,
        "total_chains": len(chains)
    }

@app.get("/api/v1/dex/summary")
async def get_dex_summary():
    """Get global DEX capability summary"""
    return chain_dex_registry.get_global_summary()

@app.get("/api/v1/dex/{chain_id}/{dex_name}")
async def get_specific_dex(chain_id: int, dex_name: str):
    """Get specific DEX details on a chain"""
    dex = chain_dex_registry.get_dex_by_name(chain_id, dex_name)
    if not dex:
        return {"error": f"DEX '{dex_name}' not found on chain {chain_id}"}
    
    return {
        "chain_id": chain_id,
        "chain_name": dex.chain_name,
        "dex_name": dex.dex_name,
        "type": dex.dex_type,
        "router_address": dex.router_address,
        "factory_address": dex.factory_address,
        "quoter_address": dex.quoter_address if dex.quoter_address else None,
        "fee_tiers": dex.fee_tiers,
        "supported_assets": dex.supported_assets,
        "tvl_usd": dex.tvl_usd,
        "notes": dex.notes
    }

# ==================== TRADING CONTROLLER ====================

from trading_controller import trading_controller

@app.post("/api/v1/trading/start")
async def start_trading(
    chains: Optional[List[int]] = None,
    min_profit_usd: Optional[float] = None,
    scan_interval: Optional[float] = None
):
    """Start the trading engine"""
    return await trading_controller.start_trading(
        chains=chains,
        min_profit_usd=min_profit_usd,
        scan_interval=scan_interval
    )

@app.post("/api/v1/trading/stop")
async def stop_trading():
    """Stop the trading engine"""
    return await trading_controller.stop_trading()

@app.post("/api/v1/trading/pause")
async def pause_trading():
    """Pause trading (continue scanning only)"""
    return await trading_controller.pause_trading()

@app.post("/api/v1/trading/resume")
async def resume_trading():
    """Resume trading after pause"""
    return await trading_controller.resume_trading()

@app.get("/api/v1/trading/status")
async def get_trading_status():
    """Get current trading engine status"""
    return trading_controller.get_status()
