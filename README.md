
```markdown
# CoinGecko Dashboard Bot V1.0

> A next-generation Python script featuring a Cyberpunk HUD interface, local database history, and smart price comparisons.

---

## 🚀 Features

| Feature | Description |
| :--- | :--- |
| **🎨 Rich UI** | Beautiful, colored tables rendered directly in your terminal using the `rich` library. |
| **🧠 Local Database** | Uses `SQLite` to remember historical data from previous runs. |
| **⚡ Multithreading** | Fetches multiple coins simultaneously for maximum speed. |
| **🔍 Smart Comparison** | Automatically calculates price changes since the *last time* you ran the bot. |
| **✅ Reliability** | Robust error handling with retry logic and detailed logging. |

---

## 📦 Installation

### 1. Clone the repo
```bash
git clone https://github.com/EliotShift/CoinGecko-Bot.git
cd CoinGecko-Bot
```

### 2. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

Edit `config.json` to set your target coins and preferences:

```json
{
  "coins": ["bitcoin", "ethereum", "solana", "ripple", "cardano"],
  "base_delay": 2,
  "max_retries": 3,
  "threads": 3,
  "include_global_data": true
}
```

---

## 🎮 Usage

Run the dashboard:

```bash
python bot.py
```

**The bot will display:**
1.  **Summary Panel:** Global market cap and BTC dominance.
2.  **Live Table:** A detailed table for each coin with current price, volume, and **price change since the last run**.
3.  **File Outputs:** A plain `.txt` report (for your blog) and a `.json` backup.

---

## 📂 Project Structure

- `bot.py` - Core logic and UI rendering.
- `history.db` - Local SQLite database (auto-created on first run).
- `logs/` - System execution logs.
- `crypto_market_data.txt` - The plain text output.

---

**Made with ❤️ by [EliotShift](https://github.com/EliotShift)**
```

---

### After you save the file, go back to the terminal and run the git commands:

```bash
git add bot.py README.md requirements.txt config.json .gitignore
git commit -m "Upgrade V1.0: Added Rich Dashboard, SQLite & Smart Comparisons"
git push origin master
```