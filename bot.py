import requests
import time
import json
import os
from datetime import datetime

# --- Configuration & Constants ---
CONFIG_FILE = "config.json"

def ensure_directory_exists(file_path):
    """Helper function to ensure the directory for the given file path exists."""
    directory = os.path.dirname(file_path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory)

def write_log(log_file_path, message):
    """Writes a log entry with a timestamp to both the console and the log file."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    
    print(log_message)  # Print to console
    
    ensure_directory_exists(log_file_path)
    try:
        with open(log_file_path, "a", encoding='utf-8') as f:
            f.write(log_entry + "\n")
    except Exception as e:
        print(f"CRITICAL: Failed to write to log file. {e}")

def load_configuration():
    """Loads the settings from config.json."""
    default_config = {
        "coins": ["bitcoin", "ethereum"],
        "base_delay": 10,
        "max_retries": 3,
        "log_file": "logs/bot.log",
        "output_file": "crypto_market_data.txt"
    }
    
    try:
        with open(CONFIG_FILE, "r", encoding='utf-8') as f:
            config = json.load(f)
            return config
    except FileNotFoundError:
        write_log(default_config['log_file'], f"Warning: {CONFIG_FILE} not found. Using default settings.")
        return default_config
    except json.JSONDecodeError:
        write_log(default_config['log_file'], f"Error: Invalid JSON in {CONFIG_FILE}. Using default settings.")
        return default_config

def fetch_single_coin_data(coin_id, config):
    """Fetches data for a single coin with retry logic."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
    
    for attempt in range(config['max_retries']):
        try:
            write_log(config['log_file'], f"Fetching data for: {coin_id} (Attempt {attempt + 1}/{config['max_retries']})")
            
            response = requests.get(url)
            
            if response.status_code == 200:
                data = response.json()
                market_data = data.get('market_data', {})
                symbol = data['symbol'].upper()
                price = market_data.get('current_price', {}).get('usd', 'N/A')
                volume = market_data.get('total_volume', {}).get('usd', 'N/A')
                change_24h = market_data.get('price_change_percentage_24h', 'N/A')
                
                output_line = (
                    f"Coin: {symbol} | "
                    f"Price: ${price:,} | "
                    f"24h Change: {change_24h}% | "
                    f"Volume: ${volume:,}"
                )
                return output_line

            elif response.status_code == 429:
                delay = config['base_delay'] * (attempt + 2)
                write_log(config['log_file'], f"Rate limit hit (429). Sleeping for {delay} seconds...")
                time.sleep(delay)
            else:
                write_log(config['log_file'], f"HTTP Error {response.status_code}: {response.text}")
                if attempt == config['max_retries'] - 1:
                    return f"Coin: {coin_id.upper()} | Status: Error {response.status_code}"

        except requests.exceptions.ConnectionError:
            write_log(config['log_file'], "Connection Error. Retrying...")
            time.sleep(config['base_delay'])
        except Exception as e:
            write_log(config['log_file'], f"Unexpected Error: {e}")
            return None

    return f"Coin: {coin_id.upper()} | Status: Failed after retries"

def main():
    """Main execution function."""
    config = load_configuration()
    write_log(config['log_file'], "==============================================")
    write_log(config['log_file'], "Starting CoinGecko Bot Execution")
    
    results = []
    
    for coin_id in config['coins']:
        data_line = fetch_single_coin_data(coin_id, config)
        if data_line:
            results.append(data_line)
        time.sleep(config['base_delay'])

    output_path = config['output_file']
    try:
        with open(output_path, "w", encoding='utf-8') as f:
            f.write("--- Cryptocurrency Market Snapshot ---\n")
            f.write(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("======================================\n\n")
            for line in results:
                f.write(line + "\n")
        write_log(config['log_file'], f"Success! Data saved to '{output_path}'.")
    except IOError as e:
        write_log(config['log_file'], f"Failed to save output file: {e}")

if __name__ == "__main__":
    main()
