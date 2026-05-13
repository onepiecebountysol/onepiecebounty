import os
import time
import base64
import requests
from dotenv import load_dotenv
from solders.keypair import Keypair
from solders.transaction import VersionedTransaction
import solana_lottery

# --- LOAD ENVIRONMENT VARIABLES ---
load_dotenv()

# 1. Solana / Gacha API Config
GACHA_API_BASE = os.getenv("GACHA_API_BASE", "https://gacha.collectorcrypt.com")
BOT_PRIVATE_KEY_STR = os.getenv("BOT_PRIVATE_KEY")

# 2. Your Next.js Lottery API Config
NEXT_API_BASE = os.getenv("DASHBOARD_API_URL", "").rstrip("/")
AUTH_TOKEN = os.getenv("DASHBOARD_API_SECRET")

# Safety check
if not all([BOT_PRIVATE_KEY_STR, NEXT_API_BASE, AUTH_TOKEN]):
    raise ValueError("Missing required environment variables! Check .env")

# Initialize Wallet
# bot_keypair = Keypair.from_json(BOT_PRIVATE_KEY_STR)
# print(f"🤖 Bot Wallet Initialized: {bot_keypair.pubkey()}")

HEADERS = {
    "Authorization": f"Bearer {AUTH_TOKEN}",
    "Content-Type": "application/json",
}


def print_tweet_announcement(slot_data, winner_addr, block_hash, open_res):
    """Formats the draw data into a clean, tweet-ready layout"""
    nft_won = open_res.get("nftWon", {})
    meta = nft_won.get("content", {}).get("metadata", {})

    card_name = meta.get("name", "Unknown Card")
    value = meta.get("insuredValue", "$0.00")
    rarity = open_res.get("rarity", "Standard")
    tx_sig = open_res.get("transactionSignature", "Unknown")

    # Shorten addresses for the tweet
    short_winner = f"{winner_addr[:4]}...{winner_addr[-4:]}"
    short_hash = (
        f"{block_hash[:6]}...{block_hash[-6:]}" if len(block_hash) > 12 else block_hash
    )

    tweet = f"""
{'='*45}
🚨 ONE PIECE BOUNTY - DRAW COMPLETE 🚨

🎰 Slot: #{slot_data.get('slot_number')}
🔗 Block Hash: {short_hash}
🏆 Winner: {short_winner}

🎁 Prize Pulled: {card_name}
💎 Rarity: {rarity}
💰 Value: {value}

Verify Tx: {tx_sig}
{'='*45}
"""
    print(tweet)


def perform_solana_draw(winner_address, pack_type="pokemon_50"):
    """Executes the actual Gacha draw on Solana."""
    print(f"💳 Generating {pack_type} for {winner_address}...")

    # 1. GENERATE
    try:
        gen_res = requests.post(
            f"{GACHA_API_BASE}/api/generatePack",
            json={
                "playerAddress": str(bot_keypair.pubkey()),
                "packType": pack_type,
                "altPlayerAddress": winner_address,
                "turbo": False,
            },
        ).json()
    except Exception as e:
        print(f"❌ Failed to reach Gacha API: {e}")
        return None

    if "transaction" not in gen_res:
        print(f"❌ API Error during generation: {gen_res}")
        return None

    memo = gen_res["memo"]

    # 2. SIGN & SUBMIT
    print("✍️ Signing transaction...")
    try:
        raw_tx = base64.b64decode(gen_res["transaction"])
        tx = VersionedTransaction.from_bytes(raw_tx)
        signatures = list(tx.signatures)
        our_signature = bot_keypair.sign_message(bytes(tx.message))

        for i, pubkey in enumerate(tx.message.account_keys):
            if str(pubkey) == str(bot_keypair.pubkey()):
                signatures[i] = our_signature
                break

        signed_tx = VersionedTransaction.populate(tx.message, signatures)

        submit_res = requests.post(
            f"{GACHA_API_BASE}/api/submitTransaction",
            json={
                "signedTransaction": base64.b64encode(bytes(signed_tx)).decode("utf-8")
            },
        ).json()

        if "error" in submit_res:
            print(f"❌ API rejected the signature: {submit_res['error']}")
            return None

    except Exception as e:
        print(f"❌ Signing Error: {e}")
        return None

    # 3. OPEN
    print("📦 Waiting 5s for Solana confirmation...")
    time.sleep(5)

    try:
        open_res = requests.post(
            f"{GACHA_API_BASE}/api/openPack", json={"memo": memo}
        ).json()
        return open_res
    except Exception as e:
        print(f"❌ Reveal API Error: {e}")
        return None


def log_to_dashboard(open_res, winner_address, slot_data, pack_cost=250):
    """Parses the won NFT and POSTs the exact log payload to the /winners route."""
    if open_res.get("success") and open_res.get("nftWon"):
        nft_won = open_res["nftWon"]
        meta = nft_won.get("content", {}).get("metadata", {})

        val_raw = meta.get("insuredValue", "0")
        try:
            val = float(str(val_raw).replace("$", "").replace(",", ""))
        except:
            val = 0.0

        img = nft_won.get("content", {}).get("links", {}).get("image", "")

        log_entry = {
            "slot": slot_data.get("block_number"),
            "seed": str(slot_data.get("block_hash")),
            "winner": winner_address,
            "nft_name": meta.get("name", "Unknown Card"),
            "rarity": open_res.get("rarity", "Unknown"),
            "nft_address": open_res.get("nft_address", "Unknown"),
            "buyback_value_raw": pack_cost,
            "buyback_value_usd": f"${val:.2f}",
            "tx": open_res.get("transactionSignature", "Unknown"),
            # FIX: Cast to integer to prevent BigInt database errors
            "timestamp": int(time.time()),
            "image_url": img,
        }

        print(
            f"🔥 SUCCESS! Won: {log_entry['nft_name']} ({log_entry['buyback_value_usd']})"
        )

        # --- POST TO THE SAME NEXT.JS API BASE ---
        try:
            winners_endpoint = f"{NEXT_API_BASE}/winners"
            print(f"📡 Sending win log to {winners_endpoint}...")

            log_res = requests.post(winners_endpoint, headers=HEADERS, json=log_entry)

            if log_res.status_code in [200, 201]:
                print("✅ Dashboard /winners updated.")
            else:
                print(f"⚠️ Failed to update dashboard: Status {log_res.status_code}")
                print(f"   Response: {log_res.text}")
        except Exception as e:
            print(f"❌ Error reaching dashboard: {e}")

    else:
        print("\n❌ FAILED TO PULL CARD")
        print(
            f"Reason: {open_res.get('error', 'Check USDC balance or Solana explorer.')}"
        )


def monitor_and_run():
    """Main loop: Polls the Next.js API and processes states."""
    print(f"🚀 Monitoring API at: {NEXT_API_BASE}/lottery/countdown")

    while True:
        try:
            # 1. Fetch Current State
            countdown_url = f"{NEXT_API_BASE}/lottery/countdown"
            res = requests.get(countdown_url).json()

            if not res.get("has_active"):
                print("😴 No active bundles. Checking again in 10s...")
                time.sleep(10)
                continue

            slot = res["slot"]
            slot_id = slot["id"]
            status = slot["status"]
            queue_len = len(res.get("all_slots", []))

            # 2. Handle State
            if status == "countdown":
                # FIX: Smart Sleep! Wake up 1 second before it settles.
                sleep_time = int(res["countdown_seconds"])

                if sleep_time > 2:
                    print(
                        f"⏳ Bundle: {res['bundle_name']} | Slot {slot['slot_number']}/{queue_len} | T-Minus: {sleep_time}s. Bot going to sleep..."
                    )
                    time.sleep(sleep_time + 1)
                else:
                    print(f"⏳ Almost time! T-Minus: {sleep_time}s...")
                    time.sleep(1)

            elif status == "settling":
                print(f"🎯 Slot {slot['slot_number']} is SETTLING. Triggering Draw...")

                draw_url = f"{NEXT_API_BASE}/lottery/slots/{slot_id}/draw"
                draw_trigger = requests.post(draw_url, headers=HEADERS)

                if draw_trigger.status_code in [200, 201]:
                    print(f"🎬 API State changed to DRAWING. Starting Solana work...")

                    print("🧪 Solana draw...")
                    winner_addr, block_hash = solana_lottery.draw(
                        slot.get("block_number")
                    )
                    print("WINNER_INFO:  ", winner_addr, " BLOCK HASH: ", block_hash)
                    slot["block_hash"] = block_hash  # Attach block hash for logging

                    # open_res = perform_solana_draw(winner_addr)

                    # --- MOCK DRAW FOR TESTING ---
                    time.sleep(3)
                    open_res = {
                        "success": True,
                        "transactionSignature": "5KMockTxSignature123456789abcdefghijklmnopqrstuvwxyz",
                        "nft_address": "MockNftMintAddress999888777666555",
                        "rarity": "Secret Rare",
                        "nftWon": {
                            "content": {
                                "metadata": {
                                    "name": "Charizard Base Set (Holo) [MOCK]",
                                    "insuredValue": "$450.00",
                                },
                                "links": {
                                    "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/6.png"
                                },
                            }
                        },
                    }
                    # -----------------------------

                    if open_res and open_res.get("success"):
                        print("💎 Draw Successful. Finalizing settlement...")

                        settle_url = f"{NEXT_API_BASE}/lottery/slots/{slot_id}/settle"
                        settle_res = requests.post(
                            settle_url, headers=HEADERS, json={"winner_id": 1}
                        )

                        if settle_res.status_code in [200, 201]:
                            print(f"🏁 Slot {slot_id} SETTLED successfully.")
                        else:
                            print(f"❌ Failed to settle slot in API: {settle_res.text}")

                        # Send the Charizard to the /winners endpoint!
                        log_to_dashboard(open_res, winner_addr, slot)

                        print_tweet_announcement(
                            slot, winner_addr, block_hash, open_res
                        )
                    else:
                        print("⚠️ Solana draw failed. Not settling in API.")
                else:
                    print(f"❌ Failed to trigger DRAWING state: {draw_trigger.text}")

            elif status == "scheduled":
                print(
                    f"📅 Slot {slot['slot_number']} is SCHEDULED. Waiting to enter countdown..."
                )
                time.sleep(15)  # Relaxed polling for scheduled state

            elif status == "drawing":
                print(f"🔄 Slot {slot_id} is already in DRAWING state. Waiting...")
                time.sleep(5)

            elif status == "settled":
                print(f"✅ Slot {slot_id} already settled. Polling for next...")
                time.sleep(5)

            else:
                time.sleep(5)

        except Exception as e:
            print(f"⚠️ Loop Error: {e}")
            time.sleep(5)


if __name__ == "__main__":
    monitor_and_run()
