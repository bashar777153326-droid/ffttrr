# ffttrr — DeepSeek Coding Bot

بوت Telegram للتحكم في نموذج DeepSeek-R1-Distill-Qwen-1.5B المضبوط للبرمجة.

## Environment variables (Railway)

| Variable | Purpose |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Bot token |
| `TELEGRAM_ALLOWED_USERS` | Allowed numeric user IDs, comma-separated |
| `GROQ_API_KEY` | (Recommended) Direct Groq key; model `llama-3.3-70b-versatile` (override with `GROQ_MODEL`) |
| `TOGETHER_API_KEY` | (Optional) Direct Together key; model `Qwen/Qwen2.5-Coder-32B-Instruct` (`TOGETHER_MODEL`) |
| `OPENROUTER_API_KEY` | (Optional) Direct OpenRouter key; model `qwen/qwen-2.5-coder-32b-instruct:free` (`OPENROUTER_MODEL`) |
| `HF_TOKEN` | Fallback Hugging Face token (see scope note below) |
| `HF_MODEL_ID` | Fallback HF model, e.g. `Qwen/Qwen2.5-Coder-32B-Instruct` |
| `MODE` | `api` |
| `MAX_NEW_TOKENS` | e.g. `2048` |
| `TEMPERATURE` | `0.3` |

Optional: `HF_PROVIDER`, `FALLBACK_MODEL_ID`, `MAX_HISTORY`, `SHOW_THINKING`.

## Provider order
Groq, then Together, then OpenRouter, then Hugging Face Router. Only providers with a key set are tried; the one that answers is logged (`Provider succeeded: ...`).

## Hugging Face fallback
`HF_TOKEN` must be a **fine-grained token** with **"Make calls to Inference Providers"** enabled, and the account needs remaining monthly inference credits. Otherwise the router returns `402 Payment Required` or `model_not_supported`.

## Avoiding Telegram 409 Conflict
Only one instance may poll a bot token. In Railway set **Replicas = 1** and `RAILWAY_DEPLOYMENT_OVERLAP_SECONDS=0`, and stop any other copy of the bot (local runs, old services). The bot uses `drop_pending_updates=True`.

## ملاحظة الذاكرة
- خطة Trial (1 GB): استخدم MODE=api — البوت يستهلك ~150 MB.
- خطة Hobby (48 GB): يمكن استخدام MODE=local.
