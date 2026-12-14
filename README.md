# Jeddah Plus Telegram Bot (@jeddahplus_bot)

Sales and support bot with the "Sara" customer-service persona.

## Setup
1. `pip install -r requirements.txt`
2. `cp .env.example .env` and fill in `BOT_TOKEN`, `ADMIN_CHAT_ID`, and `PAYPAL_EMAIL`.
3. `python bot.py`

## Flow
/start -> language (AR/EN/FR/ES/HI) -> business type -> menu
(Services, Prices, Free trial, Website, Pay now, Talk to Sara).

- Payment: PayPal, bank transfer, Barq, Mada/Visa. Receipts (photos/files) are forwarded to `ADMIN_CHAT_ID`.
- Trial / website / "Talk to Sara" messages are forwarded to `ADMIN_CHAT_ID` as leads.
- Arabic replies adapt to Gulf (default), Egyptian, Levantine, or Moroccan wording based on what the customer writes.

## Deploy
Run on any VPS with `systemd`, or on Railway/Render/Fly.io. Set the same variables as environment variables there.
Never commit `.env`.
