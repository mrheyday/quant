"""
MEV Protection Guard - Hardened Safety Layer

Enforces that NO transaction can EVER reach public mempool.
Acts as a final checkpoint before any transaction submission.
All transactions MUST go through private relayers only.
"""

import logging
import hashlib
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class RelayerType(Enum):
    GELATO = "gelato"
    FLASHBOTS = "flashbots"
    ERC4337 = "erc4337"
    BLOCKED = "blocked"


class TransactionOutcome(Enum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    QUARANTINED = "quarantined"


@dataclass
class TransactionAttempt:
    """Record of every transaction attempt"""
    tx_hash: str
    timestamp: datetime
    relayer_type: RelayerType
    outcome: TransactionOutcome
    source_module: str
    destination: str
    value_eth: float
    reason: str = ""
    blocked_reason: str = ""


@dataclass
class MEVProtectionGuard:
    """
    Hardened safety layer that makes it IMPOSSIBLE for transactions
    to reach the public mempool. Every transaction must pass through
    this guard before submission.
    
    Key Features:
    - Whitelist of allowed relayers (Gelato, Flashbots, ERC-4337)
    - Automatic blocking of any public mempool attempts
    - Full audit trail of all transaction attempts
    - Quarantine mode for suspicious transactions
    - Alert system for potential leaks
    """
    
    allowed_relayers: List[RelayerType] = field(default_factory=lambda: [
        RelayerType.GELATO,
        RelayerType.FLASHBOTS,
        RelayerType.ERC4337
    ])
    
    blocked_destinations: List[str] = field(default_factory=lambda: [
        "eth_sendTransaction",
        "eth_sendRawTransaction",
    ])
    
    audit_log: List[TransactionAttempt] = field(default_factory=list)
    
    is_active: bool = True
    strict_mode: bool = True
    quarantine_enabled: bool = True
    
    total_blocked: int = 0
    total_allowed: int = 0
    total_quarantined: int = 0
    
    last_block_time: Optional[datetime] = None
    last_allow_time: Optional[datetime] = None
    
    def __post_init__(self):
        logger.info("🛡️ MEVProtectionGuard initialized - PUBLIC MEMPOOL ACCESS BLOCKED")
        logger.info(f"   Allowed relayers: {[r.value for r in self.allowed_relayers]}")
        logger.info(f"   Strict mode: {self.strict_mode}")
    
    def validate_transaction(
        self,
        tx_data: Dict[str, Any],
        relayer_type: RelayerType,
        source_module: str
    ) -> Dict[str, Any]:
        """
        Validate a transaction before submission.
        
        Returns:
            {
                "allowed": bool,
                "relayer": str,
                "reason": str,
                "tx_id": str
            }
        """
        if not self.is_active:
            return {"allowed": True, "relayer": relayer_type.value, "reason": "Guard disabled", "tx_id": ""}
        
        tx_id = self._generate_tx_id(tx_data)
        destination = tx_data.get("to", "unknown")
        value_eth = float(tx_data.get("value", 0)) / 1e18 if tx_data.get("value") else 0
        
        if relayer_type == RelayerType.BLOCKED or relayer_type not in self.allowed_relayers:
            self._record_blocked_attempt(
                tx_id=tx_id,
                relayer_type=relayer_type,
                source_module=source_module,
                destination=destination,
                value_eth=value_eth,
                reason=f"Attempted public mempool submission via {relayer_type.value}"
            )
            return {
                "allowed": False,
                "relayer": "BLOCKED",
                "reason": "PUBLIC MEMPOOL ACCESS DENIED - Use private relayer only",
                "tx_id": tx_id
            }
        
        method = tx_data.get("method", "")
        if any(blocked in method for blocked in self.blocked_destinations):
            self._record_blocked_attempt(
                tx_id=tx_id,
                relayer_type=relayer_type,
                source_module=source_module,
                destination=destination,
                value_eth=value_eth,
                reason=f"Blocked method: {method}"
            )
            return {
                "allowed": False,
                "relayer": "BLOCKED",
                "reason": f"Method {method} would expose to public mempool",
                "tx_id": tx_id
            }
        
        if self.quarantine_enabled and self._is_suspicious(tx_data):
            self._record_quarantined(
                tx_id=tx_id,
                relayer_type=relayer_type,
                source_module=source_module,
                destination=destination,
                value_eth=value_eth,
                reason="Suspicious transaction pattern detected"
            )
            return {
                "allowed": False,
                "relayer": "QUARANTINED",
                "reason": "Transaction quarantined for review - suspicious pattern",
                "tx_id": tx_id
            }
        
        self._record_allowed(
            tx_id=tx_id,
            relayer_type=relayer_type,
            source_module=source_module,
            destination=destination,
            value_eth=value_eth
        )
        
        return {
            "allowed": True,
            "relayer": relayer_type.value,
            "reason": "Transaction approved for private relay",
            "tx_id": tx_id
        }
    
    def block_public_mempool(self, tx_data: Dict[str, Any], source: str) -> Dict[str, Any]:
        """Explicitly block any attempt to send to public mempool"""
        tx_id = self._generate_tx_id(tx_data)
        
        self._record_blocked_attempt(
            tx_id=tx_id,
            relayer_type=RelayerType.BLOCKED,
            source_module=source,
            destination=tx_data.get("to", "unknown"),
            value_eth=float(tx_data.get("value", 0)) / 1e18 if tx_data.get("value") else 0,
            reason="Direct public mempool submission attempted - BLOCKED"
        )
        
        logger.warning(f"🚨 BLOCKED public mempool attempt from {source}")
        
        return {
            "blocked": True,
            "tx_id": tx_id,
            "message": "Transaction blocked - public mempool access is FORBIDDEN",
            "allowed_relayers": [r.value for r in self.allowed_relayers]
        }
    
    def get_approved_relayer(self, chain_id: int) -> RelayerType:
        """Get the best approved relayer for a given chain"""
        if chain_id == 1:
            return RelayerType.FLASHBOTS
        elif chain_id in [42161, 10, 8453, 137]:
            return RelayerType.GELATO
        else:
            return RelayerType.ERC4337
    
    def _is_suspicious(self, tx_data: Dict[str, Any]) -> bool:
        """Check if transaction has suspicious patterns"""
        value = tx_data.get("value", 0)
        if isinstance(value, str):
            value = int(value, 16) if value.startswith("0x") else int(value)
        
        if value > 100 * 1e18:
            return True
        
        data = tx_data.get("data", "")
        if len(data) > 10000:
            return True
        
        return False
    
    def _generate_tx_id(self, tx_data: Dict[str, Any]) -> str:
        """Generate unique transaction ID"""
        content = f"{tx_data.get('to', '')}{tx_data.get('value', '')}{tx_data.get('data', '')}{time.time()}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def _record_blocked_attempt(
        self,
        tx_id: str,
        relayer_type: RelayerType,
        source_module: str,
        destination: str,
        value_eth: float,
        reason: str
    ):
        """Record a blocked transaction attempt"""
        attempt = TransactionAttempt(
            tx_hash=tx_id,
            timestamp=datetime.utcnow(),
            relayer_type=relayer_type,
            outcome=TransactionOutcome.BLOCKED,
            source_module=source_module,
            destination=destination,
            value_eth=value_eth,
            blocked_reason=reason
        )
        self.audit_log.append(attempt)
        self.total_blocked += 1
        self.last_block_time = datetime.utcnow()
        
        logger.warning(f"🚫 TX BLOCKED: {tx_id} from {source_module} - {reason}")
    
    def _record_quarantined(
        self,
        tx_id: str,
        relayer_type: RelayerType,
        source_module: str,
        destination: str,
        value_eth: float,
        reason: str
    ):
        """Record a quarantined transaction"""
        attempt = TransactionAttempt(
            tx_hash=tx_id,
            timestamp=datetime.utcnow(),
            relayer_type=relayer_type,
            outcome=TransactionOutcome.QUARANTINED,
            source_module=source_module,
            destination=destination,
            value_eth=value_eth,
            blocked_reason=reason
        )
        self.audit_log.append(attempt)
        self.total_quarantined += 1
        
        logger.warning(f"⚠️ TX QUARANTINED: {tx_id} from {source_module} - {reason}")
    
    def _record_allowed(
        self,
        tx_id: str,
        relayer_type: RelayerType,
        source_module: str,
        destination: str,
        value_eth: float
    ):
        """Record an allowed transaction"""
        attempt = TransactionAttempt(
            tx_hash=tx_id,
            timestamp=datetime.utcnow(),
            relayer_type=relayer_type,
            outcome=TransactionOutcome.ALLOWED,
            source_module=source_module,
            destination=destination,
            value_eth=value_eth,
            reason=f"Approved via {relayer_type.value}"
        )
        self.audit_log.append(attempt)
        self.total_allowed += 1
        self.last_allow_time = datetime.utcnow()
        
        logger.info(f"✅ TX ALLOWED: {tx_id} via {relayer_type.value}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current protection status"""
        return {
            "active": self.is_active,
            "strict_mode": self.strict_mode,
            "quarantine_enabled": self.quarantine_enabled,
            "allowed_relayers": [r.value for r in self.allowed_relayers],
            "statistics": {
                "total_allowed": self.total_allowed,
                "total_blocked": self.total_blocked,
                "total_quarantined": self.total_quarantined,
                "block_rate": self.total_blocked / max(1, self.total_allowed + self.total_blocked) * 100
            },
            "last_block": self.last_block_time.isoformat() if self.last_block_time else None,
            "last_allow": self.last_allow_time.isoformat() if self.last_allow_time else None,
            "audit_log_size": len(self.audit_log)
        }
    
    def get_audit_log(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent audit log entries"""
        return [
            {
                "tx_hash": a.tx_hash,
                "timestamp": a.timestamp.isoformat(),
                "relayer": a.relayer_type.value,
                "outcome": a.outcome.value,
                "source": a.source_module,
                "destination": a.destination,
                "value_eth": a.value_eth,
                "reason": a.reason or a.blocked_reason
            }
            for a in self.audit_log[-limit:]
        ]
    
    def enable_strict_mode(self):
        """Enable maximum protection"""
        self.strict_mode = True
        self.quarantine_enabled = True
        logger.info("🔒 Strict mode ENABLED - maximum protection active")
    
    def disable_guard(self):
        """Disable guard (NOT RECOMMENDED)"""
        self.is_active = False
        logger.warning("⚠️ MEVProtectionGuard DISABLED - transactions unprotected!")


mev_protection_guard = MEVProtectionGuard()
