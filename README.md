# ffttrr — DeepSeek Coding Bot

بوت Telegram للتحكم في نموذج DeepSeek-R1-Distill-Qwen-1.5B المضبوط للبرمجة.

## متغيرات البيئة على Railway

| المتغير | مطلوب | الوصف |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | نعم | رمز البوت من BotFather |
| `HF_MODEL_ID` | نعم | معرف النموذج على Hugging Face |
| `HF_TOKEN` | نعم | رمز Hugging Face (Read) |
| `TELEGRAM_ALLOWED_USERS` | موصى به | معرفات Telegram مفصولة بفواصل |
| `MODE` | لا | api / local / auto (افتراضي auto) |
| `MAX_HISTORY` | لا | 8 |
| `MAX_NEW_TOKENS` | لا | 1024 |
| `TEMPERATURE` | لا | 0.3 |
| `SHOW_THINKING` | لا | false |

## ملاحظة الذاكرة
- خطة Trial (1 GB): استخدم MODE=api — البوت يستهلك ~150 MB.
- خطة Hobby (48 GB): يمكن استخدام MODE=local.
