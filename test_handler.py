import pytest
from handler import execute_action, handle_webhook

def test_calculate_real_net_margin_standard():
    payload = {
        "listing_id": "MLB123456789",
        "sale_price": 299.9,
        "tax_regime": "simples_nacional",
        "freight_cost_fixed": 18.5,
        "is_full_fulfillment": True
    }
    result = execute_action("calculate_real_net_margin", payload, {})
    
    # Calculation: 
    # Fee: 299.9 * 0.19 = 56.981 -> 56.98
    # Tax: 299.9 * 0.06 = 17.994 -> 17.99
    # Profit: 299.9 - 56.98 - 17.99 - 18.5 = 206.43
    # Margin: 206.43 / 299.9 = 0.688329... -> 0.6883
    assert result["net_profit"] == 206.43
    assert result["margin_pct"] == 0.6883
    assert result["breakdown"]["platform_fee"] == 56.98
    assert result["breakdown"]["tax"] == 17.99

def test_enforce_repricing_floor_compliance():
    # Test case: Low margin triggers auto-pause
    payload = {
        "listing_id": "MLB_LOW_MARGIN",
        "sale_price": 50.0,
        "tax_regime": "lucro_presumido",
        "freight_cost_fixed": 10.0,
        "is_full_fulfillment": False,
        "min_margin_threshold": 0.20,
        "apply_auto_pause": True
    }
    # Fee: (50 * 0.11) + 6.0 = 11.5
    # Tax: 50 * 0.16 = 8.0
    # Profit: 50 - 11.5 - 8.0 - 10.0 = 20.5
    # Margin: 20.5 / 50 = 0.41
    result = execute_action("enforce_repricing_floor", payload, {})
    assert result["is_compliant"] is True
    assert result["action_required"] is False
    assert result["current_margin"] == 0.41

    # Test case: High threshold triggers pause
    payload["min_margin_threshold"] = 0.50
    result = execute_action("enforce_repricing_floor", payload, {})
    assert result["is_compliant"] is False
    assert result["action_required"] is True

def test_sync_tax_deduction_report():
    result = execute_action("sync_tax_deduction_report", {}, {})
    assert result["status"] == "synced"
    assert result["provider"] == "MercadoLivre_API"
    assert "timestamp" in result

def test_handle_webhook_valid_events():
    for event in ["orders/paid", "order.created", "payment_failed"]:
        result = handle_webhook(event, {"id": 123}, {})
        assert result["handled"] is True
        assert result["event_type"] == event
        assert "processed_at" in result

def test_handle_webhook_invalid_event():
    result = handle_webhook("invalid_event", {}, {})
    assert result["handled"] is False
    assert result["reason"] == "unsupported_event"

def test_boundary_and_invalid_values():
    # Test zero price
    payload = {"sale_price": 0, "freight_cost_fixed": 10.0}
    result = execute_action("calculate_real_net_margin", payload, {})
    assert result["net_profit"] == 0.0
    assert result["margin_pct"] == 0.0
    
    # Test negative price (should be handled by _to_decimal returning 0.00)
    payload = {"sale_price": -100, "freight_cost_fixed": 5.0}
    result = execute_action("calculate_real_net_margin", payload, {})
    assert result["net_profit"] == 0.0
    
    # Test invalid action
    with pytest.raises(ValueError, match="Unsupported action"):
        execute_action("unknown_action", {}, {})

def test_fixed_fee_threshold_logic():
    # Price below 79.00 gets +6.00 fixed fee
    # Price 70.00, Classic (0.11)
    # Fee: (70 * 0.11) + 6.0 = 7.7 + 6.0 = 13.7
    payload = {"sale_price": 70.0, "is_full_fulfillment": False}
    result = execute_action("calculate_real_net_margin", payload, {})
    assert result["breakdown"]["platform_fee"] == 13.7

    # Price 80.00, Classic (0.11)
    # Fee: (80 * 0.11) = 8.8
    payload = {"sale_price": 80.0, "is_full_fulfillment": False}
    result = execute_action("calculate_real_net_margin", payload, {})
    assert result["breakdown"]["platform_fee"] == 8.8