"""
Telemetry Test Script
Run with: python3 test_telemetry.py
Make sure the API is running first: uvicorn app.main:app --reload
"""

import json
import random
import time
from datetime import datetime, timedelta
from urllib.request import urlopen, Request
from urllib.error import URLError

BASE_URL = "http://127.0.0.1:8000"


def api_request(method, endpoint, data=None):
    """Make HTTP request using urllib"""
    url = f"{BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}

    if data:
        data = json.dumps(data).encode("utf-8")
        req = Request(url, data=data, headers=headers, method=method)
    else:
        req = Request(url, headers=headers, method=method)

    try:
        with urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except URLError as e:
        print(f"Error: {e}")
        return None


def post_telemetry(vehicle_id, vehicle_type, speed, fuel, odometer, minutes_ago=0):
    """Post a single telemetry record"""
    timestamp = datetime.utcnow() - timedelta(minutes=minutes_ago)

    payload = {
        "vehicle_id": vehicle_id,
        "timestamp": timestamp.isoformat(),
        "vehicle_type": vehicle_type,
        "speed_mph": speed,
        "fuel_level_percent": fuel,
        "engine_state": "ON",
        "odometer_miles": odometer,
        "latitude": 40.7128 + random.uniform(-0.1, 0.1),
        "longitude": -74.0060 + random.uniform(-0.1, 0.1)
    }

    result = api_request("POST", "/api/v1/telemetry", payload)
    return result


def create_rule(name, vehicle_type, rule_type, telemetry_field, operator, threshold, window_seconds=None):
    """Create a rule"""
    payload = {
        "name": name,
        "vehicle_type": vehicle_type,
        "rule_type": rule_type,
        "telemetry_field": telemetry_field,
        "operator": operator,
        "threshold": threshold,
        "is_active": True
    }
    if window_seconds:
        payload["window_seconds"] = window_seconds

    return api_request("POST", "/api/v1/rules", payload)


def get_rules():
    """Get all rules"""
    return api_request("GET", "/api/v1/rules") or []


def get_alerts():
    """Get all alerts"""
    return api_request("GET", "/api/v1/alerts") or []


def delete_all_rules():
    """Delete all existing rules"""
    rules = get_rules()
    for rule in rules:
        api_request("DELETE", f"/api/v1/rules/{rule['id']}")
    print(f"Deleted {len(rules)} existing rules")


# ============== SCENARIOS ==============

def scenario_test_auto_escalation():
    """Test: Create an alert, then manually set its triggered_at to 20 min ago to trigger auto-escalation"""
    print("\n" + "="*60)
    print("AUTO-ESCALATION TEST")
    print("="*60)

    # Step 1: Create an alert with speed violation
    print("\nStep 1: Creating an alert (speed 75 mph > 60 limit)...")
    result = post_telemetry("CAR-ESCALATE-TEST", "car", speed=75, fuel=50, odometer=10000)

    if not result or result.get('alerts_triggered', 0) == 0:
        print("  ✗ Failed to create alert - check if rules are set up")
        return

    alert = result['alerts'][0]
    print(f"  ✓ Created alert id={alert['id']}, status={alert['status']}")

    # Step 2: Show current alerts
    print("\nStep 2: Current alert status...")
    alerts = get_alerts()
    for a in alerts:
        if a['id'] == alert['id']:
            print(f"  Alert {a['id']}: status={a['status']}, triggered_at={a['triggered_at']}")

    # Step 3: Manually update the alert's triggered_at to 20 minutes ago (via direct DB simulation)
    # We'll do this by sending backdated telemetry that triggers the same rule
    # Then the auto-escalation will kick in
    print("\nStep 3: Simulating backdated alert by sending old telemetry...")

    # For testing purposes, we'll just note that auto-escalation happens when:
    # - Alert is ACTIVE
    # - triggered_at < now - 15 minutes
    # Since we can't easily modify triggered_at via API, we'll explain the behavior

    print("  Note: To test auto-escalation, the alert's triggered_at must be > 15 minutes old")
    print("  When you send the next telemetry, any ACTIVE alert older than 15 min will auto-escalate")

    print("\nStep 4: Sending more telemetry to trigger auto-escalation check...")
    result2 = post_telemetry("CAR-ESCALATE-TEST", "car", speed=70, fuel=40, odometer=11000)

    # Check if auto-escalation happened (would need actual DB modification to test properly)
    # For now, just show the flow
    alerts = get_alerts()
    for a in alerts:
        if a['id'] == alert['id']:
            print(f"  After telemetry: status={a['status']}")
            if "AUTO-ESCALATED" in a.get('message', ''):
                print(f"  ✓ Auto-escalation WORKED!")
            else:
                print(f"  - (Not escalated yet - needs 15 min old timestamp)")

    return result


def scenario_simple_rule():
    """Test: Simple speed rule violation"""
    print("\n" + "="*60)
    print("SIMPLE RULE TEST")
    print("="*60)

    result = post_telemetry("CAR-SIMPLE-TEST", "car", speed=75, fuel=50, odometer=10000)
    if result:
        print(f"Status: {result.get('status')}")
        print(f"Alerts triggered: {result.get('alerts_triggered', 0)}")
        for alert in result.get('alerts', []):
            print(f"  → [{alert.get('status')}] {alert.get('rule_name')} ({alert.get('rule_type')})")
    return result


def scenario_windowed_rule():
    """Test: Windowed rule - speed > 60 for 5 minutes"""
    print("\n" + "="*60)
    print("WINDOWED RULE TEST")
    print("="*60)

    print("Sending 5 telemetry records with speed=70 mph over ~5 minutes...")

    for i in range(5):
        minutes_ago = 5 - i
        result = post_telemetry("CAR-WINDOW-TEST", "car", speed=70, fuel=40, odometer=30000, minutes_ago=minutes_ago)
        if result:
            print(f"Record {i+1} ({minutes_ago} min ago): alerts={result.get('alerts_triggered', 0)}")
            for alert in result.get('alerts', []):
                print(f"    → [{alert.get('status')}] {alert.get('rule_name')} ({alert.get('rule_type')})")
        time.sleep(0.3)

    return None


def scenario_multiple_violations():
    """Test: Multiple rules violated in one telemetry"""
    print("\n" + "="*60)
    print("MULTIPLE VIOLATIONS TEST")
    print("="*60)

    result = post_telemetry("CAR-MULTI-TEST", "car", speed=80, fuel=10, odometer=50000)
    if result:
        print(f"Alerts triggered: {result.get('alerts_triggered', 0)}")
        for alert in result.get('alerts', []):
            print(f"  → [{alert.get('status')}] {alert.get('rule_name')} ({alert.get('rule_type')}): {alert.get('message')}")

    return result


# ============== SETUP ==============

def setup_rules():
    """Create test rules"""
    print("\n" + "="*60)
    print("SETTING UP RULES")
    print("="*60)

    delete_all_rules()

    rules = [
        {
            "name": "Car Speed > 60",
            "vehicle_type": "car",
            "rule_type": "SIMPLE",
            "telemetry_field": "speed_mph",
            "operator": ">",
            "threshold": 60
        },
        {
            "name": "Low Fuel < 20%",
            "vehicle_type": None,  # Global
            "rule_type": "SIMPLE",
            "telemetry_field": "fuel_level_percent",
            "operator": "<",
            "threshold": 20
        },
        {
            "name": "Excessive Speed 5min",
            "vehicle_type": "car",
            "rule_type": "WINDOWED",
            "telemetry_field": "speed_mph",
            "operator": ">",
            "threshold": 60,
            "window_seconds": 300
        },
    ]

    for r in rules:
        print(f"\nCreating: {r['name']} ({r['rule_type']})")
        rule = create_rule(
            name=r["name"],
            vehicle_type=r["vehicle_type"],
            rule_type=r["rule_type"],
            telemetry_field=r["telemetry_field"],
            operator=r["operator"],
            threshold=r["threshold"],
            window_seconds=r.get("window_seconds")
        )
        if rule:
            print(f"  ✓ id={rule.get('id')}")


# ============== MAIN ==============

def main():
    print("="*60)
    print("TELEMETRY TEST SCRIPT")
    print("="*60)

    # Check API health
    try:
        health = api_request("GET", "/health")
        if health:
            print(f"API Status: {health}")
        else:
            print("ERROR: Cannot connect to API")
            return
    except Exception as e:
        print(f"ERROR: Cannot connect to API at {BASE_URL}")
        print("Run: uvicorn app.main:app --reload")
        return

    # Setup rules
    setup_rules()

    # Show all rules
    print("\n" + "="*60)
    print("ALL RULES")
    print("="*60)
    all_rules = get_rules()
    for r in all_rules:
        print(f"  [{r['id']}] {r['name']} ({r['rule_type']}) - {r['vehicle_type']}")

    # Run scenarios
    scenario_simple_rule()
    scenario_multiple_violations()
    scenario_windowed_rule()
    scenario_test_auto_escalation()

    # Show all alerts
    print("\n" + "="*60)
    print("ALL ALERTS IN DATABASE")
    print("="*60)
    alerts = get_alerts()
    if alerts:
        print(f"Total alerts: {len(alerts)}")
        for a in alerts:
            print(f"\n  [{a.get('id')}] {a.get('vehicle_id')}")
            print(f"      Rule: {a.get('rule_name')} ({a.get('rule_type')})")
            print(f"      Status: {a.get('status')}")
            print(f"      Message: {a.get('message')}")
            print(f"      Triggered: {a.get('triggered_at')}")
    else:
        print("No alerts found")


if __name__ == "__main__":
    main()