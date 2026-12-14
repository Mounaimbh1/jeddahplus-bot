"""
Jeddah Plus - Telegram sales & support bot (@jeddahplus_bot)
Assistant persona: Sara - Customer Service, Jeddah Plus

Run:  pip install -r requirements.txt
      cp .env.example .env   (fill in values)
      python bot.py
"""
import logging
import os
import re

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()
logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
log = logging.getLogger("jeddahplus")

# ----------------------------------------------------------------------------
# Configuration (all secrets / payment details come from environment variables)
# ----------------------------------------------------------------------------
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID", "")  # your Telegram user/group id (receives leads & receipts)

PAYPAL_EMAIL = os.environ.get("PAYPAL_EMAIL", "")
BANK_NAME = os.environ.get("BANK_NAME", "")
BANK_IBAN = os.environ.get("BANK_IBAN", "")
BANK_HOLDER = os.environ.get("BANK_HOLDER", "Jeddah Plus")
BARQ_PHONE = os.environ.get("BARQ_PHONE", "")
BARQ_NAME = os.environ.get("BARQ_NAME", "Jeddah Plus")

# ----------------------------------------------------------------------------
# Language / dialect handling
# ----------------------------------------------------------------------------
LANGS = {"ar": "العربية", "en": "English", "fr": "Français", "es": "Español", "hi": "हिन्दी"}

# keyword hints used to adapt the Arabic dialect from what the customer writes
DIALECT_HINTS = {
    "eg": ["إزيك", "ازيك", "ازاي", "إزاي", "كده", "دلوقتي", "عايز", "عاوز", "ايه ده", "إيه"],
    "lv": ["شو", "كيفك", "هيك", "هلق", "بدي", "شلون", "ليش", "منيح"],
    "ma": ["واش", "بغيت", "فين", "دابا", "بزاف", "ديال", "مزيان"],
}

# Arabic greetings per dialect (gulf is the default)
GREET_AR = {
    "gulf": "هلا والله، حياك الله 🌸 أنا سارة من خدمة عملاء جدة بلس.",
    "eg": "أهلا بيك 🌸 أنا سارة من خدمة عملاء جدة بلس، إزيك؟",
    "lv": "أهلين وسهلين 🌸 أنا سارة من خدمة زبائن جدة بلس، كيفك؟",
    "ma": "مرحبا بيك 🌸 أنا سارة من خدمة الزبناء ديال جدة بلس.",
}
ASK_BIZ_AR = {
    "gulf": "وش نوع محلك؟ مطعم، صالون، محل ملابس، عيادة؟",
    "eg": "نشاطك إيه؟ مطعم، صالون، محل ملابس، عيادة؟",
    "lv": "شو نوع شغلك؟ مطعم، صالون، محل ملابس، عيادة؟",
    "ma": "شنو نوع المحل ديالك؟ مطعم، صالون، محل ملابس، عيادة؟",
}
OK_AR = {"gulf": "أبشر، طال عمرك ✅", "eg": "تمام كده ✅", "lv": "تكرم عينك ✅", "ma": "واخا، مرحبا ✅"}
NEXT_AR = {
    "gulf": "الحين اختر من القائمة وأنا حاضرة 👇",
    "eg": "دلوقتي اختار من القايمة 👇",
    "lv": "هلق اختار من القائمة 👇",
    "ma": "دابا اختار من القائمة 👇",
}

BUSINESS_TYPES = {
    "ar": ["🍽️ مطعم", "💇‍♀️ صالون", "👗 محل ملابس", "🏥 عيادة", "🏪 غير ذلك"],
    "en": ["🍽️ Restaurant", "💇‍♀️ Salon", "👗 Clothing shop", "🏥 Clinic", "🏪 Other"],
    "fr": ["🍽️ Restaurant", "💇‍♀️ Salon", "👗 Boutique", "🏥 Clinique", "🏪 Autre"],
    "es": ["🍽️ Restaurante", "💇‍♀️ Salón", "👗 Tienda de ropa", "🏥 Clínica", "🏪 Otro"],
    "hi": ["🍽️ रेस्टोरेंट", "💇‍♀️ सैलून", "👗 कपड़ों की दुकान", "🏥 क्लिनिक", "🏪 अन्य"],
}

MENU = {
    "ar": ["🛍️ خدماتنا", "💰 الأسعار", "🎁 تجربة مجانية 3 أيام", "🌐 اطلب موقع", "💳 ادفع الآن", "👩‍💼 كلم سارة"],
    "en": ["🛍️ Our services", "💰 Prices", "🎁 3-day free trial", "🌐 Order a website", "💳 Pay now", "👩‍💼 Talk to Sara"],
    "fr": ["🛍️ Nos services", "💰 Tarifs", "🎁 Essai gratuit 3 jours", "🌐 Commander un site", "💳 Payer", "👩‍💼 Parler à Sara"],
    "es": ["🛍️ Servicios", "💰 Precios", "🎁 Prueba gratis 3 días", "🌐 Pedir un sitio web", "💳 Pagar ahora", "👩‍💼 Hablar con Sara"],
    "hi": ["🛍️ हमारी सेवाएँ", "💰 कीमतें", "🎁 3 दिन मुफ़्त ट्रायल", "🌐 वेबसाइट बनवाएँ", "💳 अभी भुगतान करें", "👩‍💼 सारा से बात करें"],
}
MENU_KEYS = ["services", "prices", "trial", "website", "pay", "sara"]

TEXTS = {
    "ar": {
        "pick_lang": "اختر لغتك 👇",
        "services": (
            "🤖 <b>بوت واتساب / تيليجرام لمحلك</b>\n"
            "يرد على عملاءك 24/7، ياخذ الطلبات، ويتكلم 5 لغات (عربي، إنجليزي، فرنسي، إسباني، هندي).\n"
            "🎁 3 أيام تجربة مجانية!\n\n"
            "🌐 <b>موقع فاخر لمحلك</b>\n"
            "تصميم احترافي + زر واتساب + خرائط قوقل + منيو + حجز مواعيد."
        ),
        "prices": (
            "💰 <b>الأسعار</b>\n\n"
            "🤖 <b>البوت</b>\n<s>550 ريال</s> ➜ <b>499 ريال / شهر</b>\n"
            "🔥 عرض الإطلاق لأول 10 محلات في جدة + 3 أيام مجاناً\n\n"
            "🌐 <b>الموقع الفاخر</b>\n<s>1500 ريال</s> ➜ <b>1199 ريال</b> (مرة وحدة)\n"
            "يشمل: التصميم، زر واتساب، خرائط قوقل، المنيو، الحجز"
        ),
        "trial": "🎁 ممتاز! عشان نفعّل لك التجربة المجانية 3 أيام، أرسل لي: اسم المحل + رقم جوالك.",
        "website": "🌐 حلو! أرسل لي: اسم المحل + نوع النشاط + رقم جوالك، وفريقنا يتواصل معك لتجهيز الموقع.",
        "sara": "👩‍💼 اكتب لي رسالتك وأنا أوصلها لفريق خدمة العملاء، ويرجعون لك بأسرع وقت.",
        "pay_pick": "💳 اختر طريقة الدفع 👇",
        "paypal": "💳 <b>PayPal</b>\nأرسل المبلغ لهذا الإيميل:\n<code>{paypal}</code>",
        "bank": "🏦 <b>تحويل بنكي</b>\nالبنك: {bank}\nIBAN: <code>{iban}</code>\nاسم الحساب: {holder}\n\nأرسل صورة التحويل هنا 📸",
        "barq": "📲 <b>برق</b>\nالرقم: <code>{phone}</code>\nالاسم: {name}\n\nحوّل على برق لهذا الرقم وأرسل صورة التحويل 📸",
        "card": "💳 الحين أرسل لك رابط الدفع (مدى / Visa). لحظات وفريقنا يرسله لك هنا.",
        "lead_ok": "وصلني ✅ فريقنا بيتواصل معك قريب إن شاء الله.",
        "receipt_ok": "استلمت صورة التحويل 🌸 بنراجعها ونأكد لك بأسرع وقت.",
        "honest": (
            "أنا سارة، المساعدة الآلية لخدمة عملاء جدة بلس 🌸 "
            "وإذا تبي تكلم أحد من الفريق مباشرة اضغط «كلم سارة» وأوصّل رسالتك لهم."
        ),
        "fallback": "ما فهمت عليك تماماً 🙏 اختر من القائمة، أو اضغط «كلم سارة».",
        "back": "⬅️ القائمة",
        "greet": "👋",
        "ask_biz": "",
        "ok": "✅",
        "next": "👇",
    },
    "en": {
        "pick_lang": "Choose your language 👇",
        "services": (
            "🤖 <b>WhatsApp / Telegram Bot for your business</b>\n"
            "Answers your customers 24/7, takes orders, speaks 5 languages (Arabic, English, French, Spanish, Hindi).\n"
            "🎁 3 days free trial!\n\n"
            "🌐 <b>Premium website</b>\n"
            "Luxury design + WhatsApp button + Google Maps + Menu + Booking."
        ),
        "prices": (
            "💰 <b>Prices</b>\n\n"
            "🤖 <b>Bot</b>\n<s>550 SAR</s> ➜ <b>499 SAR / month</b>\n"
            "🔥 Launch offer for the first 10 shops in Jeddah + 3 days free\n\n"
            "🌐 <b>Premium website</b>\n<s>1500 SAR</s> ➜ <b>1199 SAR</b> one-time\n"
            "Includes: design, WhatsApp button, Google Maps, menu, booking"
        ),
        "trial": "🎁 Great! To activate your 3-day free trial, send me: business name + your phone number.",
        "website": "🌐 Perfect! Send me: business name + business type + phone number and our team will contact you.",
        "sara": "👩‍💼 Write your message and I'll pass it to our customer service team. They'll get back to you shortly.",
        "pay_pick": "💳 Choose a payment method 👇",
        "paypal": "💳 <b>PayPal</b>\nSend the amount to this email:\n<code>{paypal}</code>",
        "bank": "🏦 <b>Bank transfer</b>\nBank: {bank}\nIBAN: <code>{iban}</code>\nAccount holder: {holder}\n\nSend the transfer receipt here 📸",
        "barq": "📲 <b>Barq</b>\nNumber: <code>{phone}</code>\nName: {name}\n\nTransfer via Barq to this number and send the receipt here 📸",
        "card": "💳 I'll send you the payment link (Mada / Visa) shortly - our team will share it here.",
        "lead_ok": "Got it ✅ our team will contact you soon.",
        "receipt_ok": "Receipt received 🌸 we'll verify it and confirm as soon as possible.",
        "honest": (
            "I'm Sara, Jeddah Plus's automated customer-service assistant 🌸 "
            "If you'd like to talk to a team member, tap “Talk to Sara” and I'll pass your message on."
        ),
        "fallback": "I didn't quite get that 🙏 Please pick from the menu or tap “Talk to Sara”.",
        "back": "⬅️ Menu",
        "greet": "Hello and welcome 🌸 I'm Sara from Jeddah Plus customer service.",
        "ask_biz": "What type of business do you have? Restaurant, salon, clothing shop, clinic?",
        "ok": "Sure ✅",
        "next": "Pick from the menu 👇",
    },
    "fr": {
        "pick_lang": "Choisissez votre langue 👇",
        "services": (
            "🤖 <b>Bot WhatsApp / Telegram pour votre commerce</b>\n"
            "Répond à vos clients 24h/24, prend les commandes, parle 5 langues.\n🎁 3 jours d'essai gratuit !\n\n"
            "🌐 <b>Site web premium</b>\nDesign luxe + bouton WhatsApp + Google Maps + menu + réservation."
        ),
        "prices": (
            "💰 <b>Tarifs</b>\n\n🤖 <b>Bot</b>\n<s>550 SAR</s> ➜ <b>499 SAR / mois</b>\n"
            "🔥 Offre de lancement pour les 10 premiers commerces de Jeddah + 3 jours gratuits\n\n"
            "🌐 <b>Site premium</b>\n<s>1500 SAR</s> ➜ <b>1199 SAR</b> paiement unique"
        ),
        "trial": "🎁 Parfait ! Pour activer l'essai gratuit de 3 jours, envoyez : nom du commerce + numéro de téléphone.",
        "website": "🌐 Super ! Envoyez : nom du commerce + type d'activité + téléphone, notre équipe vous contacte.",
        "sara": "👩‍💼 Écrivez votre message, je le transmets à l'équipe qui vous répondra rapidement.",
        "pay_pick": "💳 Choisissez un mode de paiement 👇",
        "paypal": "💳 <b>PayPal</b>\nEnvoyez le montant à cet e-mail :\n<code>{paypal}</code>",
        "bank": "🏦 <b>Virement bancaire</b>\nBanque : {bank}\nIBAN : <code>{iban}</code>\nTitulaire : {holder}\n\nEnvoyez la preuve de virement ici 📸",
        "barq": "📲 <b>Barq</b>\nNuméro : <code>{phone}</code>\nNom : {name}\n\nFaites le virement Barq puis envoyez la preuve ici 📸",
        "card": "💳 Je vous envoie le lien de paiement (Mada / Visa) dans un instant.",
        "lead_ok": "Bien reçu ✅ notre équipe vous contactera bientôt.",
        "receipt_ok": "Justificatif reçu 🌸 nous le vérifions et revenons vers vous.",
        "honest": (
            "Je suis Sara, l'assistante automatisée du service client Jeddah Plus 🌸 "
            "Pour parler à un membre de l'équipe, touchez « Parler à Sara »."
        ),
        "fallback": "Je n'ai pas bien compris 🙏 Choisissez dans le menu ou touchez « Parler à Sara ».",
        "back": "⬅️ Menu",
        "greet": "Bonjour et bienvenue 🌸 Je suis Sara du service client Jeddah Plus.",
        "ask_biz": "Quel type de commerce avez-vous ? Restaurant, salon, boutique, clinique ?",
        "ok": "Très bien ✅",
        "next": "Choisissez dans le menu 👇",
    },
    "es": {
        "pick_lang": "Elige tu idioma 👇",
        "services": (
            "🤖 <b>Bot de WhatsApp / Telegram para tu negocio</b>\n"
            "Atiende a tus clientes 24/7, toma pedidos y habla 5 idiomas.\n🎁 ¡3 días de prueba gratis!\n\n"
            "🌐 <b>Sitio web premium</b>\nDiseño de lujo + botón de WhatsApp + Google Maps + menú + reservas."
        ),
        "prices": (
            "💰 <b>Precios</b>\n\n🤖 <b>Bot</b>\n<s>550 SAR</s> ➜ <b>499 SAR / mes</b>\n"
            "🔥 Oferta de lanzamiento para los primeros 10 negocios de Yeda + 3 días gratis\n\n"
            "🌐 <b>Sitio premium</b>\n<s>1500 SAR</s> ➜ <b>1199 SAR</b> pago único"
        ),
        "trial": "🎁 ¡Genial! Para activar tu prueba gratis de 3 días, envíame: nombre del negocio + teléfono.",
        "website": "🌐 ¡Perfecto! Envíame: nombre del negocio + tipo de negocio + teléfono y nuestro equipo te contactará.",
        "sara": "👩‍💼 Escribe tu mensaje y lo paso a nuestro equipo, te responderán pronto.",
        "pay_pick": "💳 Elige un método de pago 👇",
        "paypal": "💳 <b>PayPal</b>\nEnvía el importe a este correo:\n<code>{paypal}</code>",
        "bank": "🏦 <b>Transferencia bancaria</b>\nBanco: {bank}\nIBAN: <code>{iban}</code>\nTitular: {holder}\n\nEnvía aquí el comprobante 📸",
        "barq": "📲 <b>Barq</b>\nNúmero: <code>{phone}</code>\nNombre: {name}\n\nTransfiere por Barq y envía aquí el comprobante 📸",
        "card": "💳 En un momento te envío el enlace de pago (Mada / Visa).",
        "lead_ok": "Recibido ✅ nuestro equipo te contactará pronto.",
        "receipt_ok": "Comprobante recibido 🌸 lo verificamos y te confirmamos.",
        "honest": (
            "Soy Sara, la asistente automatizada de atención al cliente de Jeddah Plus 🌸 "
            "Si quieres hablar con una persona del equipo, toca «Hablar con Sara»."
        ),
        "fallback": "No te entendí bien 🙏 Elige del menú o toca «Hablar con Sara».",
        "back": "⬅️ Menú",
        "greet": "Hola y bienvenido 🌸 Soy Sara de atención al cliente de Jeddah Plus.",
        "ask_biz": "¿Qué tipo de negocio tienes? ¿Restaurante, salón, tienda de ropa, clínica?",
        "ok": "Claro ✅",
        "next": "Elige del menú 👇",
    },
    "hi": {
        "pick_lang": "अपनी भाषा चुनें 👇",
        "services": (
            "🤖 <b>आपके बिज़नेस के लिए WhatsApp / Telegram बॉट</b>\n"
            "24/7 ग्राहकों को जवाब देता है, ऑर्डर लेता है, 5 भाषाओं में बात करता है।\n🎁 3 दिन मुफ़्त ट्रायल!\n\n"
            "🌐 <b>प्रीमियम वेबसाइट</b>\nलक्ज़री डिज़ाइन + WhatsApp बटन + Google Maps + मेनू + बुकिंग।"
        ),
        "prices": (
            "💰 <b>कीमतें</b>\n\n🤖 <b>बॉट</b>\n<s>550 SAR</s> ➜ <b>499 SAR / माह</b>\n"
            "🔥 जेद्दा की पहली 10 दुकानों के लिए लॉन्च ऑफ़र + 3 दिन मुफ़्त\n\n"
            "🌐 <b>प्रीमियम वेबसाइट</b>\n<s>1500 SAR</s> ➜ <b>1199 SAR</b> एक बार"
        ),
        "trial": "🎁 बढ़िया! 3 दिन का मुफ़्त ट्रायल शुरू करने के लिए भेजें: दुकान का नाम + फ़ोन नंबर।",
        "website": "🌐 बढ़िया! भेजें: दुकान का नाम + बिज़नेस का प्रकार + फ़ोन नंबर, हमारी टीम आपसे संपर्क करेगी।",
        "sara": "👩‍💼 अपना संदेश लिखें, मैं उसे हमारी टीम तक पहुँचा दूँगी, वे जल्द जवाब देंगे।",
        "pay_pick": "💳 भुगतान का तरीका चुनें 👇",
        "paypal": "💳 <b>PayPal</b>\nइस ईमेल पर राशि भेजें:\n<code>{paypal}</code>",
        "bank": "🏦 <b>बैंक ट्रांसफ़र</b>\nबैंक: {bank}\nIBAN: <code>{iban}</code>\nखाताधारक: {holder}\n\nट्रांसफ़र की रसीद यहाँ भेजें 📸",
        "barq": "📲 <b>Barq</b>\nनंबर: <code>{phone}</code>\nनाम: {name}\n\nइस नंबर पर Barq से ट्रांसफ़र करें और रसीद यहाँ भेजें 📸",
        "card": "💳 मैं अभी आपको पेमेंट लिंक (Mada / Visa) भेजती हूँ।",
        "lead_ok": "मिल गया ✅ हमारी टीम जल्द संपर्क करेगी।",
        "receipt_ok": "रसीद मिल गई 🌸 हम जाँचकर आपको बताएँगे।",
        "honest": (
            "मैं सारा हूँ, Jeddah Plus की ऑटोमेटेड कस्टमर-सर्विस असिस्टेंट 🌸 "
            "टीम के किसी सदस्य से बात करने के लिए «सारा से बात करें» दबाएँ।"
        ),
        "fallback": "मैं समझ नहीं पाई 🙏 कृपया मेनू से चुनें या «सारा से बात करें» दबाएँ।",
        "back": "⬅️ मेनू",
        "greet": "नमस्ते, स्वागत है 🌸 मैं Jeddah Plus कस्टमर सर्विस से सारा हूँ।",
        "ask_biz": "आपका बिज़नेस किस प्रकार का है? रेस्टोरेंट, सैलून, कपड़ों की दुकान, क्लिनिक?",
        "ok": "ज़रूर ✅",
        "next": "मेनू से चुनें 👇",
    },
}

PAY_LABELS = {
    "ar": ["PayPal", "تحويل بنكي", "برق", "مدى / Visa"],
    "en": ["PayPal", "Bank transfer", "Barq", "Mada / Visa"],
    "fr": ["PayPal", "Virement bancaire", "Barq", "Mada / Visa"],
    "es": ["PayPal", "Transferencia", "Barq", "Mada / Visa"],
    "hi": ["PayPal", "बैंक ट्रांसफ़र", "Barq", "Mada / Visa"],
}
PAY_KEYS = ["paypal", "bank", "barq", "card"]

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
HONESTY_RE = re.compile(
    r"(بوت|روبوت|آلي|ذكاء|انسان|إنسان|بشر|حقيقي|real person|human|robot|\bbot\b|\bAI\b|chatbot|"
    r"humain|robot|persona real|humano|इंसान|रोबोट)",
    re.IGNORECASE,
)


def lang_of(ctx: ContextTypes.DEFAULT_TYPE) -> str:
    return ctx.user_data.get("lang", "ar")


def dialect_of(ctx: ContextTypes.DEFAULT_TYPE) -> str:
    return ctx.user_data.get("dialect", "gulf")


def detect_dialect(text: str, current: str) -> str:
    for dialect, words in DIALECT_HINTS.items():
        if any(w in text for w in words):
            return dialect
    return current


def detect_lang(text: str):
    """Very light auto-detection for free text."""
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    low = text.lower()
    if any(w in low for w in ["bonjour", "salut", "merci", "je veux", "prix", "s'il"]):
        return "fr"
    if any(w in low for w in ["hola", "gracias", "quiero", "precio", "buenas"]):
        return "es"
    if re.search(r"[a-z]", low):
        return "en"
    return None


def menu_keyboard(lang: str) -> InlineKeyboardMarkup:
    labels = MENU[lang]
    rows = [
        [InlineKeyboardButton(labels[0], callback_data="m:services"), InlineKeyboardButton(labels[1], callback_data="m:prices")],
        [InlineKeyboardButton(labels[2], callback_data="m:trial")],
        [InlineKeyboardButton(labels[3], callback_data="m:website")],
        [InlineKeyboardButton(labels[4], callback_data="m:pay"), InlineKeyboardButton(labels[5], callback_data="m:sara")],
    ]
    return InlineKeyboardMarkup(rows)


def back_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton(TEXTS[lang]["back"], callback_data="m:menu")]])


def pay_keyboard(lang: str) -> InlineKeyboardMarkup:
    labels = PAY_LABELS[lang]
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(labels[0], callback_data="p:paypal"), InlineKeyboardButton(labels[1], callback_data="p:bank")],
            [InlineKeyboardButton(labels[2], callback_data="p:barq"), InlineKeyboardButton(labels[3], callback_data="p:card")],
            [InlineKeyboardButton(TEXTS[lang]["back"], callback_data="m:menu")],
        ]
    )


def user_tag(update: Update) -> str:
    u = update.effective_user
    name = u.full_name if u else "?"
    uname = f"@{u.username}" if u and u.username else "no username"
    uid = u.id if u else "?"
    return f"{name} ({uname}, id {uid})"


async def notify_admin(ctx: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    if not ADMIN_CHAT_ID:
        log.warning("ADMIN_CHAT_ID not set - lead not forwarded: %s", text)
        return
    try:
        await ctx.bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)
    except Exception:  # noqa: BLE001
        log.exception("Failed to notify admin")


async def send_menu(chat, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(ctx)
    if lang == "ar":
        text = f"{OK_AR[dialect_of(ctx)]}\n{NEXT_AR[dialect_of(ctx)]}"
    else:
        text = f"{TEXTS[lang]['ok']}\n{TEXTS[lang]['next']}"
    await chat.send_message(text, reply_markup=menu_keyboard(lang))


# ----------------------------------------------------------------------------
# Handlers
# ----------------------------------------------------------------------------
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    ctx.user_data.clear()
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(LANGS["ar"], callback_data="l:ar"), InlineKeyboardButton(LANGS["en"], callback_data="l:en")],
            [InlineKeyboardButton(LANGS["fr"], callback_data="l:fr"), InlineKeyboardButton(LANGS["es"], callback_data="l:es")],
            [InlineKeyboardButton(LANGS["hi"], callback_data="l:hi")],
        ]
    )
    await update.effective_chat.send_message(
        "👋 هلا والله! أنا سارة من خدمة عملاء جدة بلس 🌸\nاختر لغتك / Choose your language 👇",
        reply_markup=kb,
    )


async def on_language(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    lang = q.data.split(":")[1]
    ctx.user_data["lang"] = lang
    ctx.user_data.setdefault("dialect", "gulf")

    if lang == "ar":
        d = dialect_of(ctx)
        greet, ask = GREET_AR[d], ASK_BIZ_AR[d]
    else:
        greet, ask = TEXTS[lang]["greet"], TEXTS[lang]["ask_biz"]

    biz = BUSINESS_TYPES[lang]
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(biz[0], callback_data="b:restaurant"), InlineKeyboardButton(biz[1], callback_data="b:salon")],
            [InlineKeyboardButton(biz[2], callback_data="b:clothing"), InlineKeyboardButton(biz[3], callback_data="b:clinic")],
            [InlineKeyboardButton(biz[4], callback_data="b:other")],
        ]
    )
    await q.edit_message_text(f"{greet}\n\n{ask}", reply_markup=kb)


async def on_business(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    ctx.user_data["business"] = q.data.split(":")[1]
    await q.edit_message_reply_markup(reply_markup=None)
    await send_menu(update.effective_chat, ctx)


async def on_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    lang = lang_of(ctx)
    t = TEXTS[lang]
    action = q.data.split(":")[1]
    chat = update.effective_chat

    if action == "menu":
        ctx.user_data.pop("await", None)
        await send_menu(chat, ctx)
    elif action in ("services", "prices"):
        await chat.send_message(t[action], parse_mode=ParseMode.HTML, reply_markup=menu_keyboard(lang))
    elif action in ("trial", "website", "sara"):
        ctx.user_data["await"] = action
        await chat.send_message(t[action], reply_markup=back_keyboard(lang))
    elif action == "pay":
        await chat.send_message(t["pay_pick"], reply_markup=pay_keyboard(lang))


async def on_pay(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    lang = lang_of(ctx)
    t = TEXTS[lang]
    method = q.data.split(":")[1]
    chat = update.effective_chat

    if method == "paypal":
        msg = t["paypal"].format(paypal=PAYPAL_EMAIL or "-")
    elif method == "bank":
        msg = t["bank"].format(bank=BANK_NAME or "-", iban=BANK_IBAN or "-", holder=BANK_HOLDER)
    elif method == "barq":
        msg = t["barq"].format(phone=BARQ_PHONE or "-", name=BARQ_NAME)
    else:
        msg = t["card"]
        await notify_admin(ctx, f"💳 Mada/Visa payment link requested by {user_tag(update)}")

    ctx.user_data["await"] = "receipt" if method in ("bank", "barq", "paypal") else None
    await chat.send_message(msg, parse_mode=ParseMode.HTML, reply_markup=back_keyboard(lang))


async def on_receipt(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Photos / documents (transfer receipts) are forwarded to the admin."""
    lang = lang_of(ctx)
    if ADMIN_CHAT_ID:
        try:
            await update.message.forward(chat_id=ADMIN_CHAT_ID)
        except Exception:  # noqa: BLE001
            log.exception("Failed to forward receipt")
    await notify_admin(ctx, f"🧾 Receipt/file from {user_tag(update)} | business: {ctx.user_data.get('business', '?')}")
    await update.effective_chat.send_message(TEXTS[lang]["receipt_ok"], reply_markup=menu_keyboard(lang))


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()
    if not text:
        return

    # first contact without /start
    if "lang" not in ctx.user_data:
        guess = detect_lang(text) or "ar"
        ctx.user_data["lang"] = guess
        ctx.user_data["dialect"] = "gulf"
    if lang_of(ctx) == "ar":
        ctx.user_data["dialect"] = detect_dialect(text, dialect_of(ctx))

    lang = lang_of(ctx)
    t = TEXTS[lang]
    chat = update.effective_chat

    # Honest answer if the customer asks whether they're talking to a bot / a person
    if HONESTY_RE.search(text) and len(text) < 80:
        await chat.send_message(t["honest"], reply_markup=menu_keyboard(lang))
        return

    pending = ctx.user_data.get("await")
    if pending in ("trial", "website", "sara", "receipt"):
        label = {"trial": "🎁 FREE TRIAL", "website": "🌐 WEBSITE ORDER", "sara": "👩‍💼 MESSAGE", "receipt": "💳 PAYMENT NOTE"}[pending]
        await notify_admin(
            ctx,
            f"{label}\nFrom: {user_tag(update)}\nBusiness type: {ctx.user_data.get('business', '?')}\n\n{text}",
        )
        ctx.user_data.pop("await", None)
        await chat.send_message(t["lead_ok"], reply_markup=menu_keyboard(lang))
        return

    # simple keyword routing
    low = text.lower()
    if any(w in low for w in ["سعر", "اسعار", "أسعار", "بكم", "كم", "price", "prix", "precio", "cost", "कीमत"]):
        await chat.send_message(t["prices"], parse_mode=ParseMode.HTML, reply_markup=menu_keyboard(lang))
    elif any(w in low for w in ["خدم", "service", "bot", "بوت", "servicio", "सेवा"]):
        await chat.send_message(t["services"], parse_mode=ParseMode.HTML, reply_markup=menu_keyboard(lang))
    elif any(w in low for w in ["دفع", "pay", "paiement", "pago", "भुगतान", "تحويل"]):
        await chat.send_message(t["pay_pick"], reply_markup=pay_keyboard(lang))
    elif any(w in low for w in ["مطعم", "restaurant", "صالون", "salon", "عيادة", "clinic", "ملابس", "shop", "محل"]):
        ctx.user_data["business"] = text[:40]
        await send_menu(chat, ctx)
    else:
        await chat.send_message(t["fallback"], reply_markup=menu_keyboard(lang))


def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN is not set. Copy .env.example to .env and fill it in.")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", lambda u, c: send_menu(u.effective_chat, c)))
    app.add_handler(CallbackQueryHandler(on_language, pattern=r"^l:"))
    app.add_handler(CallbackQueryHandler(on_business, pattern=r"^b:"))
    app.add_handler(CallbackQueryHandler(on_menu, pattern=r"^m:"))
    app.add_handler(CallbackQueryHandler(on_pay, pattern=r"^p:"))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.ALL, on_receipt))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    log.info("Jeddah Plus bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
