import json
import hmac
import hashlib
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from datetime import datetime, timezone
from typing import Dict, Any, Optional

ML_FEE_CLASSIC = Decimal("0.11")
ML_FEE_PREMIUM = Decimal("0.19")
FIXED_FEE_THRESHOLD = Decimal("79.00")
FIXED_FEE_VALUE = Decimal("6.00")

def _to_decimal(val: Any) -> Decimal:
    try:
        return Decimal(str(val))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0.00")

def _calculate_tax(price: Decimal, regime: str) -> Decimal:
    rates = {"simples_nacional": Decimal("0.06"), "lucro_presumido": Decimal("0.16")}
    return (price * rates.get(regime, Decimal("0.16"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def _calculate_net_margin(payload: Dict[str, Any]) -> Dict[str, Any]:
    price = _to_decimal(payload.get("sale_price", 0))
    freight = _to_decimal(payload.get("freight_cost_fixed", 0))
    is_full = bool(payload.get("is_full_fulfillment", False))
    
    if price <= 0:
        return {"net_profit": 0.0, "margin_pct": 0.0, "breakdown": {"platform_fee": 0.0, "tax": 0.0, "freight": float(freight)}}
    
    fee_rate = ML_FEE_PREMIUM if is_full else ML_FEE_CLASSIC
    platform_fee = (price * fee_rate) + (FIXED_FEE_VALUE if price < FIXED_FEE_THRESHOLD else 0)
    tax = _calculate_tax(price, str(payload.get("tax_regime", "lucro_presumido")))
    
    net_profit = price - platform_fee - tax - freight
    margin = (net_profit / price).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    
    return {
        "net_profit": float(net_profit.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "margin_pct": float(margin),
        "breakdown": {
            "platform_fee": float(platform_fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "tax": float(tax),
            "freight": float(freight)
        }
    }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    if action == "calculate_real_net_margin":
        return _calculate_net_margin(payload)
    elif action == "enforce_repricing_floor":
        metrics = _calculate_net_margin(payload)
        threshold = _to_decimal(payload.get("min_margin_threshold", 0.12))
        is_safe = Decimal(str(metrics["margin_pct"])) >= threshold
        return {
            "listing_id": payload.get("listing_id"),
            "is_compliant": bool(is_safe),
            "action_required": bool(payload.get("apply_auto_pause", False)) and not is_safe,
            "current_margin": metrics["margin_pct"]
        }
    elif action == "sync_tax_deduction_report":
        return {"status": "synced", "timestamp": datetime.now(timezone.utc).isoformat(), "provider": "MercadoLivre_API"}
    raise ValueError(f"Unsupported action: {action}")

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    handled_events = ["orders/paid", "order.created", "payment_failed"]
    if event_type not in handled_events:
        return {"handled": False, "event_type": event_type, "reason": "unsupported_event"}
    
    result = {"action": "verify_margin" if event_type != "payment_failed" else "alert_seller", "status": "processed"}
    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "result": result
    }

def verify_hmac(signature: str, body: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)