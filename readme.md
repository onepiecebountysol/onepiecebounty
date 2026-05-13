# 🏴‍☠️ OnePiece Bounty
### Hold. Win. Earn OnePiece cards.

OnePiece Bounty is a fully automated on-chain game built on **Solana** that distributes real One Piece card pulls to lucky holders through blockchain-powered lotteries. Every pack opening ties directly back to holders.

---

## 📜 Overview
OnePiece Bounty converts trading activity into automated One Piece pack openings through an entirely on-chain process.

Trading taxes accumulate in SOL and are periodically swapped into USDC. From there, automated backend infrastructure interacts directly with **Collector Crypt** to purchase and open sealed One Piece products. 

The NFT/card received from the opening is then assigned to a randomly selected holder and transferred directly to their wallet.

### 📊 Real-Time Dashboard Data
All lottery data is reflected automatically on the dashboard, including:
- **Winning wallet**
- **Card pulled**
- **Block slot**
- **Block hash**
- **Timestamp**
- **Distribution transaction**
- **Lottery ID**

---

## ⚙️ How It Works

### 1. Fees → Packs
The entire process is automated end-to-end:
`Trading Taxes` ➡️ `SOL Accumulation` ➡️ `On-Chain SOL/USDC Swap` ➡️ `Collector Crypt Purchase API` ➡️ `Automatic Pack Opening`

### 2. Randomness & Winner Selection
Winner selection is powered entirely by the Solana blockchain. Randomness is derived from future Solana block hashes, which cannot be predicted or manipulated.

**Lottery Flow:**
1. **Block Slot Published**
2. **Block Hash Produced**
3. **Winner Selected**

> [!IMPORTANT]
> The lottery code is fully open-source and publicly verifiable.

**Entry Logic:**
Entries are weighted by holdings:
- **More tokens held** = more entries
- **More entries** = higher probability of winning
- Lotteries occur in bundles of 3 published block slots.

---

## 📦 Pack Openings
All lotteries currently use:
- **$250 One Piece packs**
- Purchased and opened through **Collector Crypt**

---

## 🖥️ Dashboard
The website automatically reflects every completed lottery in real time.
- **Winning wallet** & **Card pulled**
- **Lottery number** & **Block slot/hash**
- **Transaction links** & **Distribution proof**
- **Historical wins**

---

## 🔍 Transparency
OnePiece Bounty is designed to be fully transparent and verifiable.
- **Open-source** lottery logic.
- **Public** block slots and hashes.
- **On-chain** transactions for all distributions.
- **No centralized randomness** is ever used.

---

## 💳 Payout Wallet
All payouts and distributions are handled through the official project wallet:
`onepiecebounty.sol`

---

## 🤝 Partnership
OnePiece Bounty operates in partnership with **Collector Crypt** for automated One Piece product purchasing and openings.

## 🏗️ Built On
- **Solana** (High-speed L1)
- **On-chain randomness**
- **Automated backend infrastructure**
- **Collector Crypt integrations**

---

## ⚠️ Disclaimer
OnePiece Bounty is an entertainment and collectible-based system. Participation involves blockchain transactions and probabilistic outcomes. Always do your own research before participating.