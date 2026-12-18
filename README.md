# ffttrr — DeepSeek Coding Bot

بوت Telegram للتحكم في نموذج DeepSeek-R1-Distill-Qwen-1.5B المضبوط للبرمجة.

## متغيرات البيئة على Railway

| المتغير | مطلوب | الوصف |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | نعم | رمز البوت من BotFather |
| `HF_MODEL_ID` | نعم | معرف نموذج مدعوم في الراوتر، مثل deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B (النماذج المخصصة غير مدعومة) |
| `HF_TOKEN` | نعم | رمز Hugging Face (Read) |
| `TELEGRAM_ALLOWED_USERS` | موصى به | معرفات Telegram مفصولة بفواصل |
| `HF_PROVIDER` | لا | مزود Inference (افتراضي featherless-ai) |
| `FALLBACK_MODEL_ID` | لا | نموذج احتياطي مثل Qwen/Qwen2.5-Coder-1.5B-Instruct |
| `MODE` | لا | api / local / auto (افتراضي api) |
| `MAX_HISTORY` | لا | 8 |
| `MAX_NEW_TOKENS` | لا | 1024 |
| `TEMPERATURE` | لا | 0.3 |
| `SHOW_THINKING` | لا | false |

## ملاحظة الذاكرة
- خطة Trial (1 GB): استخدم MODE=api — البوت يستهلك ~150 MB.
- خطة Hobby (48 GB): يمكن استخدام MODE=local.
