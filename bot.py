import requests
import time
import json
import os
import sqlite3
import signal
import sys
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

# --- Configuration & Constants ---
CONFIG_FILE = "config.json"
DB_NAME = "history.db"

# --- Database Manager ---
class CryptoDB:
    def __init__(self, db_name):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.create_table()

    def create_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coin_id TEXT,
                symbol TEXT,
                price REAL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()

    def get_last_price(self, coin_id):
        cursor = self.conn.cursor()
        cursor.execute("SELECT price FROM prices WHERE coin_id = ? ORDER BY timestamp DESC LIMIT 1", (coin_id,))
        result = cursor.fetchone()
        return result[0] if result else None

    def save_price(self, coin_id, symbol, price):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO prices (coin_id, symbol, price) VALUES (?, ?, ?)", (coin_id, symbol, price))
        self.conn.commit()

# --- Bot Logic ---
class CryptoBot:
    def __init__(self, config_file):
        self.config_file = config_file
        self.config = self.load_configuration()
        self.db = CryptoDB(DB_NAME)
        self.console = Console() # Rich Console
        self.stop_event = False
        
        signal.signal(signal.SIGINT, self.signal_handler)

    def signal_handler(self, signum, frame):
        self.console.print("\n[bold red]STOP REQUESTED. Exiting safely...[/bold red]")
        self.stop_event = True

    def load_configuration(self):
        # --- Defaults ---
        default_config = {
            "coins": ["bitcoin", "ethereum"],
            "base_delay": 2,
            "max_retries": 3,
            "log_file": "logs/bot.log",
            "output_file": "crypto_market_data.txt",
            "include_global_data": True,
            "threads": 3  # Default for old configs
        }
        
        try:
            with open(self.config_file, "r", encoding='utf-8') as f:
                user_config = json.load(f)
                # Merge: User config overrides defaults
                default_config.update(user_config)
                return default_config
        except FileNotFoundError:
            return default_config

    def fetch_single_coin_data(self, coin_id):
        if self.stop_event: return None
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
        
        for attempt in range(self.config['max_retries']):
            if self.stop_event: return None
            try:
                response = requests.get(url)
                if response.status_code == 200:
                    data = response.json()
                    m = data['market_data']
                    return {
                        "id": coin_id,
                        "symbol": data['symbol'].upper(),
                        "price": m.get('current_price', {}).get('usd', 0),
                        "change_24h": m.get('price_change_percentage_24h', 0),
                        "volume": m.get('total_volume', {}).get('usd', 0)
                    }
                elif response.status_code == 429:
                    time.sleep(self.config['base_delay'] * (attempt + 2))
                else:
                    return None
            except requests.exceptions.RequestException:
                if self.stop_event: return None
                time.sleep(1)
        return None

    def render_dashboard(self, global_stats, coin_data_list):
        """Renders beautiful Rich UI"""
        self.console.clear()
        
        # 1. Global Panel
        global_text = Text()
        if global_stats:
            global_text.append(f"Market Cap: ${global_stats['cap']:,.2f}\n", style="cyan")
            global_text.append(f"BTC Dominance: {global_stats['dom']}%", style="yellow")
        
        panel = Panel(global_text, title="[bold magenta]GLOBAL MARKET SNAPSHOT[/bold magenta]", border_style="bright_blue")
        self.console.print(panel)
        self.console.print()

        # 2. Coin Data Table
        table = Table(title="[bold green]LIVE COIN TRACKER[/bold green]")
        table.add_column("Coin", style="cyan", no_wrap=True)
        table.add_column("Price (USD)", style="white")
        table.add_column("24h Change", justify="right")
        table.add_column("Since Last Run", justify="right") # Smart Feature
        table.add_column("Volume", justify="right", style="dim")

        txt_lines = []
        json_list = []

        for item in coin_data_list:
            # DB Logic: Get last price
            last_price = self.db.get_last_price(item['id'])
            self.db.save_price(item['id'], item['symbol'], item['price'])
            
            # Calculate Change
            if last_price:
                diff = item['price'] - last_price
                percent = (diff / last_price) * 100
                if diff >= 0:
                    diff_str = f"+${diff:,.2f} ({percent:+.2f}%)"
                    diff_style = "green"
                else:
                    diff_str = f"-${abs(diff):,.2f} ({percent:+.2f}%)"
                    diff_style = "red"
            else:
                diff_str = "N/A (First Run)"
                diff_style = "dim"

            # Format 24h Change
            ch_24h = item['change_24h']
            ch_24h_str = f"{ch_24h:+.2f}%"
            ch_24h_style = "green" if ch_24h >= 0 else "red"

            # Add to Table
            table.add_row(
                f"{item['symbol']}",
                f"${item['price']:,.2f}",
                Text(ch_24h_str, style=ch_24h_style),
                Text(diff_str, style=diff_style),
                f"${item['volume']:,.0f}"
            )

            # Prepare File Output
            formatted_line = (
                f"Coin: {item['symbol']} | "
                f"Price: ${item['price']:,.2f} | "
                f"24h: {ch_24h_str} | "
                f"Since Last: {diff_str} | "
                f"Vol: ${item['volume']:,.0f}"
            )
            txt_lines.append(formatted_line)
            json_list.append(item)

        self.console.print(table)
        return txt_lines, json_list

    def run(self):
        # --- V1.0 Startup Banner ---
        header_text = "[bold cyan]CoinGecko Dashboard Bot V1.0[/bold cyan]\n[italic]System Ready...[/italic]"
        self.console.print(Panel(header_text, border_style="bright_blue"))
        self.console.print()

        coins = self.config['coins']
        self.console.print(f"[bold blue]Fetching data for {len(coins)} coins...[/bold blue]")
        
        # 1. Global Stats
        global_stats = {}
        if self.config.get('include_global_data'):
            try:
                r = requests.get("https://api.coingecko.com/api/v3/global")
                if r.status_code == 200:
                    d = r.json()['data']
                    global_stats['cap'] = d['total_market_cap']['usd']
                    global_stats['dom'] = d['market_cap_percentage']['btc']
            except:
                pass

        # 2. Threaded Fetch
        results = []
        with ThreadPoolExecutor(max_workers=self.config.get('threads', 3)) as executor:
            futures = {executor.submit(self.fetch_single_coin_data, coin): coin for coin in coins}
            for future in as_completed(futures):
                if self.stop_event: break
                res = future.result()
                if res: results.append(res)

        # Sort results for consistency
        results.sort(key=lambda x: x['symbol'])

        # 3. Render Dashboard & Process Data
        txt_lines, json_list = self.render_dashboard(global_stats, results)

        # 4. Save to Files
        txt_lines.insert(0, f"Generated at: {datetime.now()}")
        if global_stats:
             txt_lines.insert(1, f"Market Cap: ${global_stats['cap']:,.2f}")
             txt_lines.insert(2, f"BTC Dominance: {global_stats['dom']}%")
             txt_lines.insert(3, "==========================")

        try:
            with open(self.config['output_file'], "w", encoding='utf-8') as f:
                f.write("\n".join(txt_lines))
            
            json_path = self.config['output_file'].replace('.txt', '.json')
            with open(json_path, "w", encoding='utf-8') as f:
                json.dump(json_list, f, indent=4)
            
            self.console.print(f"\n[green]✅ Success! Files saved.[/green]")
            
        except IOError as e:
            self.console.print(f"[red]Error saving files: {e}[/red]")

if __name__ == "__main__":
    bot = CryptoBot(CONFIG_FILE)
    bot.run()