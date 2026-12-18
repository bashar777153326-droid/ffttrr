import os, re, asyncio, logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)  # httpx INFO lines include the bot token in the URL
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ALLOWED_USERS = [int(x.strip()) for x in os.environ.get("TELEGRAM_ALLOWED_USERS","").split(",") if x.strip()]
HF_MODEL_ID = os.environ.get("HF_MODEL_ID","")
HF_TOKEN = os.environ.get("HF_TOKEN","")
HF_PROVIDER = os.environ.get("HF_PROVIDER","auto")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY","")
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY","")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY","")
GROQ_MODEL = os.environ.get("GROQ_MODEL","llama-3.3-70b-versatile")
TOGETHER_MODEL = os.environ.get("TOGETHER_MODEL","Qwen/Qwen2.5-Coder-32B-Instruct")
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL","qwen/qwen-2.5-coder-32b-instruct:free")
PROVIDER_FALLBACKS = ["auto", "hf-inference", "novita", "together", "groq", "featherless-ai"]
FALLBACK_MODEL_ID = os.environ.get("FALLBACK_MODEL_ID","")
MODE = os.environ.get("MODE","api")
MAX_HISTORY = int(os.environ.get("MAX_HISTORY","8"))
MAX_NEW_TOKENS = int(os.environ.get("MAX_NEW_TOKENS","1024"))
TEMPERATURE = float(os.environ.get("TEMPERATURE","0.3"))
SHOW_THINKING = os.environ.get("SHOW_THINKING","false").lower() == "true"
SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT",
    "You are an expert programming assistant. Provide correct, concise, "
    "well-commented code. Always respond in the user's language. "
    "Use markdown code blocks for code.")

history = {}
_state = {"mode": None, "model": None, "tokenizer": None, "loaded": False}

def detect_mode():
    if MODE != "auto":
        return MODE
    return "api" if HF_TOKEN else "local"

def ensure_loaded():
    if _state["loaded"]:
        return
    m = detect_mode()
    _state["mode"] = m
    if m == "api":
        logger.info("Mode: HF Inference API")
        _state["loaded"] = True
        return
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(HF_MODEL_ID, trust_remote_code=True, token=HF_TOKEN or None)
    kw = {"trust_remote_code": True, "token": HF_TOKEN or None}
    if torch.cuda.is_available():
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4")
        kw["device_map"] = "auto"
    else:
        kw["torch_dtype"] = torch.float32
        kw["device_map"] = "cpu"
    model = AutoModelForCausalLM.from_pretrained(HF_MODEL_ID, **kw)
    model.eval()
    _state["model"] = model
    _state["tokenizer"] = tok
    _state["loaded"] = True

def strip_thinking(text):
    if SHOW_THINKING:
        return text
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

def build_messages(prompt, chat_id):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in history.get(chat_id, [])[-MAX_HISTORY:]:
        msgs.append(m)
    msgs.append({"role": "user", "content": prompt})
    return msgs

def api_generate(messages):
    from huggingface_hub import InferenceClient
    models = [HF_MODEL_ID] + ([FALLBACK_MODEL_ID] if FALLBACK_MODEL_ID and FALLBACK_MODEL_ID != HF_MODEL_ID else [])
    last = None
    if HF_PROVIDER in ("auto", ""):
        providers = list(PROVIDER_FALLBACKS)
    else:
        providers = [HF_PROVIDER] + [p for p in PROVIDER_FALLBACKS if p != HF_PROVIDER]
    for model_id in models:
        for prov in providers:
            try:
                client = InferenceClient(model=model_id, token=HF_TOKEN, provider=None if prov == "auto" else prov)
                resp = client.chat_completion(messages=messages, max_tokens=MAX_NEW_TOKENS, temperature=TEMPERATURE)
                return resp.choices[0].message.content or ""
            except Exception as e:
                last = e
                logger.warning("Inference failed provider=%s model=%s error=%s: %s", prov, model_id, type(e).__name__, str(e)[:300])
    raise ProviderError(last)

class ProviderError(Exception):
    pass

def openai_compat_generate(name, base_url, key, model, messages):
    import httpx
    r = httpx.post(base_url + "/chat/completions",
        headers={"Authorization": "Bearer " + key},
        json={"model": model, "messages": messages, "max_tokens": MAX_NEW_TOKENS, "temperature": TEMPERATURE},
        timeout=120)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"] or ""

def provider_chain():
    chain = []
    if GROQ_API_KEY:
        chain.append(("groq", lambda m: openai_compat_generate("groq", "https://api.groq.com/openai/v1", GROQ_API_KEY, GROQ_MODEL, m)))
    if TOGETHER_API_KEY:
        chain.append(("together", lambda m: openai_compat_generate("together", "https://api.together.xyz/v1", TOGETHER_API_KEY, TOGETHER_MODEL, m)))
    if OPENROUTER_API_KEY:
        chain.append(("openrouter", lambda m: openai_compat_generate("openrouter", "https://openrouter.ai/api/v1", OPENROUTER_API_KEY, OPENROUTER_MODEL, m)))
    if HF_TOKEN and HF_MODEL_ID:
        chain.append(("huggingface", api_generate))
    return chain

def chain_generate(messages):
    last = None
    for name, fn in provider_chain():
        try:
            text = fn(messages)
            logger.info("Provider succeeded: %s", name)
            return text
        except Exception as e:
            last = e
            logger.warning("Provider %s failed: %s: %s", name, type(e).__name__, str(e)[:300])
    raise ProviderError(last or "no provider configured")

def generate_sync(prompt, chat_id):
    ensure_loaded()
    messages = build_messages(prompt, chat_id)
    if _state["mode"] == "api":
        text = chain_generate(messages)
    else:
        import torch
        tok = _state["tokenizer"]; model = _state["model"]
        prompt_str = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tok(prompt_str, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS, temperature=TEMPERATURE, do_sample=TEMPERATURE > 0, top_p=0.95)
        gen = out[0][inputs.input_ids.shape[1]:]
        text = tok.decode(gen, skip_special_tokens=True)
    return strip_thinking(text)

def allowed(update):
    if not ALLOWED_USERS:
        return True
    return update.effective_user.id in ALLOWED_USERS

async def cmd_start(update, ctx):
    if not allowed(update):
        return await update.message.reply_text("غير مصرح.")
    await update.message.reply_text("مساعد برمجي جاهز. أرسل طلبك البرمجي مباشرة.\nالأوامر: /reset /stats /help")

async def cmd_help(update, ctx):
    if not allowed(update):
        return
    await update.message.reply_text("أرسل طلبك البرمجي مباشرة (مثال: اكتب دالة بايثون لفرز قائمة).")

async def cmd_reset(update, ctx):
    if not allowed(update):
        return
    history[update.effective_chat.id] = []
    await update.message.reply_text("تم مسح السياق.")

async def cmd_stats(update, ctx):
    if not allowed(update):
        return
    ensure_loaded()
    await update.message.reply_text(f"المزودون: {', '.join(n for n, _ in provider_chain())}\nالوضع: {_state['mode']}\nالسياق: {len(history.get(update.effective_chat.id, []))} رسالة")

async def on_message(update, ctx):
    if not allowed(update):
        return await update.message.reply_text("غير مصرح.")
    chat_id = update.effective_chat.id
    prompt = (update.message.text or "").strip()
    if not prompt:
        return
    placeholder = await update.message.reply_text("جاري التفكير...")
    try:
        text = await asyncio.to_thread(generate_sync, prompt, chat_id)
    except ProviderError:
        await placeholder.edit_text("تعذر الوصول إلى النموذج حاليًا. حاول لاحقًا.")
        return
    except Exception:
        logger.exception("Generation failed")
        await placeholder.edit_text("حدث خطأ غير متوقع.")
        return
    if not text:
        await placeholder.edit_text("لم يُنتج النموذج ردًا.")
        return
    CHUNK = 4000
    if len(text) <= CHUNK:
        try:
            await placeholder.edit_text(text)
        except Exception:
            await placeholder.edit_text(text[:CHUNK])
    else:
        await placeholder.edit_text(text[:CHUNK])
        for i in range(CHUNK, len(text), CHUNK):
            await update.message.reply_text(text[i:i+CHUNK])
    history.setdefault(chat_id, []).extend([{"role": "user", "content": prompt}, {"role": "assistant", "content": text}])
    if len(history[chat_id]) > MAX_HISTORY * 2:
        history[chat_id] = history[chat_id][-MAX_HISTORY * 2:]

def main():
    if not BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN مطلوب")
    if not provider_chain():
        raise SystemExit("Set at least one of GROQ_API_KEY, TOGETHER_API_KEY, OPENROUTER_API_KEY, or HF_TOKEN+HF_MODEL_ID")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
        logger.error("Exception while handling an update:", exc_info=context.error)
    app.add_error_handler(error_handler)
    logger.info("Bot starting...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
