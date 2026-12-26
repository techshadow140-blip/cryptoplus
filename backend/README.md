# Crypto Plus v1.0

AI-Powered Crypto Signal Bot with Mini App Support for Telegram

## Features

- 📊 **Market Tracker** — Real-time prices, 24h change, market cap
- 💼 **Portfolio Tracker** — Track your crypto investments
- 🔔 **Price Alerts** — Automatic alert system with background monitoring
- 📱 **Mini App** — Full-featured web app integrated with Telegram
- 📋 **Full Reports** — RSI, MACD, Risk Assessment
- 🎯 **BUY/SELL/HOLD Signals** — AI + Fallback analysis
- 🏆 **17,500+ coins indexed** via CoinGecko
- 📡 **Binance WebSocket** — Real-time price updates
- 🔗 **Webhook Support** — Production-ready webhook mode
- 🆓 **Unlimited free access** for everyone

## Installation

### Prerequisites

- Python 3.13 or higher
- pip package manager
- Telegram Bot Token from [@BotFather](https://t.me/botfather)

### Setup

1. **Clone the repository**
   ```bash
   cd E:\HExTrade
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   
   Create a `.env` file in the project root:
   ```env
   # Required
   BOT_TOKEN="9028918164:AAHXn0BT5aWqyTMBYJ-0GfTY0rZ2H9QeZiY"
   OPENROUTER_API_KEY="your_openrouter_api_key"
   
   # Optional
   ADMIN_TELEGRAM_ID=0
   COINGECKO_API_KEY=
   FREE_SIGNALS_PER_DAY=999999
   AI_MODEL="openai/gpt-4o-mini"
   AI_TEMPERATURE=0.7
   AI_MAX_TOKENS=800
   COINGECKO_API_TIMEOUT=30
   
   # Mini App Configuration
   MINI_APP_URL=https://your-mini-app-url.com
   PUBLIC_BASE_URL=https://your-backend-url.com
   TELEGRAM_WEBHOOK_SECRET=your_random_secret_string
   BINANCE_API_KEY=your_binance_api_key
   BINANCE_API_SECRET=your_binance_api_secret
   ```

4. **Run the bot**
   ```bash
   python main.py
   ```

## Configuration

### Bot Token

Get your bot token from [@BotFather](https://t.me/botfather):
1. Start a chat with @BotFather
2. Send `/newbot`
3. Follow the instructions to create your bot
4. Copy the provided token

### Mini App Setup

1. **Deploy your Mini App** (frontend) to a hosting service (Netlify, Vercel, etc.)
2. **Set the Mini App URL** in BotFather for your bot
3. **Configure the environment variables**:
   - `MINI_APP_URL` — Your deployed Mini App URL
   - `PUBLIC_BASE_URL` — Your backend URL (where this bot runs)
   - `TELEGRAM_WEBHOOK_SECRET` — A random secret string for webhook verification

### Webhook Mode (Production)

For production deployment with webhook support:

1. **Deploy the bot** to a server with HTTPS support
2. **Set environment variables** for webhook mode
3. **The bot will automatically**:
   - Configure the Telegram webhook
   - Start a FastAPI server on port 8000
   - Handle incoming webhook updates
   - Run background alert monitoring

### Polling Mode (Development)

For local development without webhook:
- Leave `PUBLIC_BASE_URL` and `TELEGRAM_WEBHOOK_SECRET` empty
- The bot will run in polling mode
- Background alert monitoring still works

## Commands

### Basic Commands

- `/start` — Start the bot and see the menu
- `/help` — View all available commands
- `/signal <coin>` — Get trading signal (e.g., `/signal BTC`)
- `/report <coin>` — Get full analysis report
- `/market` — View market overview
- `/top` — View top coins
- `/stats` — View your statistics

### Portfolio Commands

- `/portfolio` — View your portfolio
- `/add <coin> <amount> <price>` — Add to portfolio
- `/remove <id>` — Remove from portfolio

### Alert Commands

- `/alert <coin> <price> [above/below] [recurring]` — Set price alert
- `/alerts` — View your alerts
- `/removealert <id>` — Remove an alert

### Multi-Asset Commands

- `/stock <symbol>` — Indian stocks (NSE/BSE)
- `/commodity <symbol>` — Commodities (Gold, Oil, etc.)
- `/etf <symbol>` — ETFs
- `/index <symbol>` — Market indices
- `/search <query>` — Search across all assets

## Mini App Features

The Mini App provides a full web interface with:

- 📊 **Live market data** with real-time updates
- 📈 **Interactive charts** with multiple timeframes
- 🔔 **Alert management** with visual interface
- 💼 **Portfolio tracking** with P&L calculations
- 📱 **Telegram integration** with seamless authentication
- 🎨 **Telegram theme** support for native look and feel

## Alert System

The bot includes an automatic alert monitoring system:

- **Background monitoring** checks alerts every 30 seconds
- **Binance WebSocket** provides real-time price updates (when configured)
- **Recurring alerts** can be set with the `recurring` keyword
- **Instant notifications** sent when alerts trigger

Example:
```
/alert BTC 70000 above recurring
```

## Database

The bot uses SQLite for data persistence:

- `crypto_plus.db` — Main database file
- Tables:
  - `users` — User information
  - `signal_usage` — Signal usage tracking
  - `portfolio` — Portfolio holdings
  - `alerts` — Price alerts
  - `requested_coins` — Popular coin requests

## Architecture

### Components

- **main.py** — Main bot application with FastAPI webhook server
- **services/multi_asset_manager.py** — Multi-asset data management
- **data/** — JSON data files for assets (stocks, commodities, etc.)

### Technologies

- **python-telegram-bot** — Telegram Bot API wrapper
- **FastAPI** — Web framework for webhook endpoint
- **Uvicorn** — ASGI server for FastAPI
- **WebSockets** — Binance real-time price feeds
- **CoinGecko API** — Cryptocurrency data
- **OpenRouter API** — AI-powered analysis

## Deployment

### Local Development

```bash
python main.py
```

### Production with Webhook

1. Deploy to a server with HTTPS
2. Set webhook environment variables
3. Run with webhook mode enabled
4. The bot will automatically configure Telegram webhook

### Docker Deployment

```dockerfile
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "main.py"]
```

Build and run:
```bash
docker build -t crypto-plus .
docker run --env-file .env -p 8000:8000 crypto-plus
```

## Troubleshooting

### Bot not responding

1. Check if `BOT_TOKEN` is correct in `.env`
2. Verify the bot is running: `python main.py`
3. Check logs in `logs/` directory

### Mini App not opening

1. Ensure `MINI_APP_URL` is set in `.env`
2. Verify the URL is accessible
3. Check BotFather Mini App configuration

### Webhook not working

1. Ensure `PUBLIC_BASE_URL` is HTTPS
2. Verify `TELEGRAM_WEBHOOK_SECRET` matches
3. Check server firewall allows port 8000

### Alerts not triggering

1. Check if alert monitoring is running in logs
2. Verify coin symbol is correct
3. Ensure price target is reasonable

## Support

For issues and questions:
- Check the logs in `logs/` directory
- Verify all environment variables are set
- Ensure all dependencies are installed

## License

Proprietary — Authorized Security Testing Use Only

## Credits

Developed by HEx Firm Development Team
