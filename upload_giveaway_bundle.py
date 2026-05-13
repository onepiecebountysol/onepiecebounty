import os
import json
import requests
import httpx
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from dotenv import load_dotenv

# --- LOAD ENVIRONMENT VARIABLES ---
load_dotenv()

RPC_URL = os.getenv("RPC_URL")
LOTTERY_API_BASE = os.getenv("DASHBOARD_API_URL")
AUTH_TOKEN = os.getenv("DASHBOARD_API_SECRET")

# Configuration for test values
STARTING_LOTTERY_VALUE = 250

if not all([RPC_URL, LOTTERY_API_BASE, AUTH_TOKEN]):
    raise ValueError(
        "Missing required environment variables in .env! (RPC_URL, DASHBOARD_API_URL, DASHBOARD_API_SECRET)"
    )

HEADERS = {"Authorization": f"Bearer {AUTH_TOKEN}", "Content-Type": "application/json"}


class RpcClient:
    def __init__(self, rpc_url: str, timeout_s: float = 60.0):
        self.rpc_url = rpc_url
        self.client = httpx.Client(timeout=timeout_s)

    def get_slot(self) -> int:
        payload = {"jsonrpc": "2.0", "id": 1, "method": "getSlot"}
        resp = self.client.post(self.rpc_url, json=payload).json()
        return int(resp["result"])

    def get_block_time(self, slot: int) -> int:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getBlockTime",
            "params": [slot],
        }
        resp = self.client.post(self.rpc_url, json=payload).json()
        if resp.get("result") is None:
            raise RuntimeError(f"Timestamp not available for slot {slot}")
        return int(resp["result"])

    def close(self):
        self.client.close()


def generate_flexible_slots(
    rpc: RpcClient, num_slots: int, start_delay_minutes: int, interval_minutes: int
) -> List[Dict]:
    print(f"📡 Connecting to RPC to get current network state...")
    curr_slot = rpc.get_slot()
    curr_time_ts = rpc.get_block_time(curr_slot)
    curr_dt = datetime.fromtimestamp(curr_time_ts, tz=timezone.utc)

    print(f"🔗 Current Network Slot: {curr_slot}")
    print(f"⏰ Current Network Time: {curr_dt.isoformat()}")

    slots = []

    for i in range(num_slots):
        offset_minutes = start_delay_minutes + (i * interval_minutes)
        offset_seconds = offset_minutes * 60

        target_dt = curr_dt + timedelta(seconds=offset_seconds)
        estimated_slots_ahead = int(offset_seconds / 0.4)
        target_slot = curr_slot + estimated_slots_ahead

        slots.append(
            {
                "slot_number": i + 1,
                "block_number": target_slot,
                "expected_mining_time": target_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "lottery_value": STARTING_LOTTERY_VALUE,
            }
        )

        print(
            f"   ↳ Predicted Slot {i+1}: {target_slot} at {target_dt.strftime('%H:%M:%S UTC')}"
        )

    return slots


def create_test_bundle(
    name: str, num_slots: int = 3, start_delay: int = 2, interval: int = 5
):
    rpc = RpcClient(RPC_URL)
    try:
        slots = generate_flexible_slots(rpc, num_slots, start_delay, interval)
        payload = {"name": name, "slots": slots}

        # --- BULLETPROOF URL CONSTRUCTION ---
        # 1. Strip trailing slashes from your .env variable
        clean_base = LOTTERY_API_BASE.rstrip("/")

        # 2. Append the route exactly
        endpoint = f"{clean_base}/lottery/bundles"

        print(f"\n🚀 Creating Bundle: '{name}' with {num_slots} slots...")
        print(f"🎯 Target URL: {endpoint}")

        # Send request
        response = requests.post(endpoint, headers=HEADERS, json=payload)

        # --- REDIRECT DETECTOR ---
        if response.history:
            print(
                "\n⚠️  WARNING: A redirect occurred! Python drops Auth headers on redirects."
            )
            for resp in response.history:
                print(f"   ↳ Redirected from: {resp.url} [{resp.status_code}]")
            print(f"   ↳ Final URL: {response.url}")

        if response.status_code in [200, 201]:
            data = response.json()
            bundle = data.get("bundle", {})
            print(f"\n✅ SUCCESS! Bundle Created.")
            print(f"   Bundle ID: {bundle.get('id')}")
            print(f"   Total Value: {bundle.get('bundle_value')}")
        else:
            print(f"\n❌ FAILED to create bundle. Status: {response.status_code}")
            print(f"   Response: {response.text}")

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        rpc.close()


if __name__ == "__main__":
    create_test_bundle(name="Launch bundle!", num_slots=3, start_delay=1, interval=3)
