# AI Gateway

1. `pip install -r requirements.txt`
2. Copy `config.example.json` to `config.json`. Add your providers, model names, and prices.
3. Set each environment variable named in `key_env`. Make up a long random value for each app key.
4. `python gateway.py`, then `python report.py` to see today's use.

The gateway runs on this computer only. It does not support streaming.
