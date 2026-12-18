"""Resolve each turn independently. Only local services supply amounts."""
import re
from app.services import agents


def detect(text):
    q = text.casefold()
    if re.search(r"[ಀ-೿]|\b(eshtu|estu|nagadu|nanna|ideya|beku)\b", q):
        return "Kannada"
    if re.search(r"[ऀ-ॿ]", q):
        return "Hinglish" if re.search(r"\b(cash|balance|sales|payment|profit|customer|business)\b", q) else "Hindi"
    if re.search(r"\b(mera|meri|kitna|kitni|hai|hain|kya|mujhe|mere|batao|bakaya|paisa|hoga|dikhao|kaise|karo|munafa|abhi|haan|nahi)\b", q):
        return "Hinglish"
    if re.search("[a-z]", q):
        return "English"


def intent(q, previous):
    text = q.casefold()
    if re.search("overview|financial position|full report|business summary|पूरी रिपोर्ट|ಅವಲೋಕನ", text):
        return "overview"
    if re.search("shortage|cash gap|shortfall|कमी|ಕೊರತೆ", text):
        return "gap"
    if re.search("if .*collect|mil jaye|mil jaaye|if .*paid|if .*recover", text):
        return "conditional"
    if re.search("upcoming payments|obligations|supplier|due this week|आगामी|देय|ಪಾವತಿಸಬೇಕಾದ", text):
        return "due"
    if previous == "cash" and re.fullmatch(r"(yes.*|sure|please|haan.*|हाँ.*|ಹೌದು.*|go ahead)[.!?। ]*", text):
        return "due"
    if re.search("revenue|राजस्व|ಆದಾಯ", text):
        return "revenue"
    if re.search("expenses?|kharcha|खर्च|ಖರ್ಚು", text):
        return "expense"
    if re.search("profit|munafa|लाभ|मुनाफ|ಲಾಭ", text):
        return "profit"
    if re.search("cash|balance|नकद|कैश|बैलेंस|ನಗದು|nagadu|ಹಣ", text) and not re.search("forecast|projected|expected|next month", text):
        return "cash"
    if previous and re.search("tell me more|explain that|again|more detail|विस्तार|ವಿವರ", text):
        return previous
    return "summary"


def select(q, topic, previous, plan):
    local = agents.classify(q)
    if topic == "overview":
        return ["finance", "recovery", "reconciliation", "security", "growth"]
    if topic == "conditional":
        return ["finance", "recovery"]
    if topic in ("cash", "due", "profit", "gap", "revenue", "expense"):
        return list(dict.fromkeys(["finance", *(k for k in local if k != "security" or
            re.search("receipt|suspicious|security|fraud|रसीद|ರಸೀದಿ", q.lower()))]))
    if len(local) > 1 and "finance" in local and re.search("kitna|kitni", q.lower()):
        local.remove("finance")
    if local:
        return local
    if previous and re.search("more|that|again|why|explain|details|विस्तार|ವಿವರ", q.lower()):
        return [previous]
    return list(dict.fromkeys(plan.agents)) if plan else []


def render(key, data, lang, topic, plan, q):
    def say(en, hi, kn, mix):
        return {"English": en, "Hindi": hi, "Kannada": kn, "Hinglish": mix}[lang]

    money = agents.money
    if key == "finance":
        f = data["week"]
        cash = money(f.cash_balance_paise).removesuffix(".00")
        due = money(f.upcoming_obligations_paise)
        gap = money(f.projected_shortage_paise)
        if topic == "cash":
            # Gemini chooses among reviewed phrasings. Interpolate facts only here.
            direct = plan and plan.phrasing == "available"
            line = say(f"You have {cash} available in cash." if direct else f"Your current cash balance is {cash}.",
                       f"अभी आपके पास {cash} नकद हैं।" if direct else f"आपका मौजूदा कैश बैलेंस {cash} है।",
                       f"ಈಗ ನಿಮ್ಮ ಬಳಿ {cash} ನಗದು ಇದೆ." if direct else f"ನಿಮ್ಮ ಪ್ರಸ್ತುತ ನಗದು ಶಿಲ್ಕು {cash} ಇದೆ.",
                       f"Abhi aapke paas {cash} cash hai." if direct else f"Aapka current cash balance {cash} hai.")
            return line + say(" Would you like me to check your upcoming payments?",
                              " क्या मैं आने वाले भुगतान भी देखूँ?", " ಮುಂಬರುವ ಪಾವತಿಗಳನ್ನೂ ಪರಿಶೀಲಿಸಲೇ?",
                              " Kya main upcoming payments bhi check karun?")
        if topic == "due":
            return say(f"You have {due} due in the next seven days.", f"अगले सात दिनों में {due} देने हैं।",
                       f"ಮುಂದಿನ ಏಳು ದಿನಗಳಲ್ಲಿ ನೀವು {due} ಪಾವತಿಸಬೇಕು.", f"Agle saat din mein {due} pay karne hain.")
        if topic == "revenue":
            revenue = money(f.revenue_paise)
            return say(f"Your revenue for the last 30 days is {revenue}.",
                       f"पिछले 30 दिनों का राजस्व {revenue} है।", f"ಕಳೆದ 30 ದಿನಗಳ ಆದಾಯ {revenue}.",
                       f"Pichhle 30 din ka revenue {revenue} hai.")
        if topic == "expense":
            cost = money(f.operating_expenses_paise)
            return say(f"Operating expenses totaled {cost} over the last 30 days.",
                       f"पिछले 30 दिनों का परिचालन खर्च {cost} है।", f"ಕಳೆದ 30 ದಿನಗಳ ನಿರ್ವಹಣಾ ವೆಚ್ಚ {cost}.",
                       f"Pichhle 30 din mein operating expenses {cost} the.")
        if topic == "profit":
            value = money(f.net_operating_profit_paise)
            return say(f"Your operating profit for the last 30 days is {value}.",
                       f"पिछले 30 दिनों का परिचालन लाभ {value} है।", f"ಕಳೆದ 30 ದಿನಗಳ ನಿರ್ವಹಣಾ ಲಾಭ {value}.",
                       f"Pichhle 30 din ka operating profit {value} hai.")
        if topic == "gap":
            available = money(f.cash_balance_paise + f.expected_receipts_paise)
            return say(f"Cash and expected receipts total {available}. With {due} due this week, the projected shortfall is {gap}.",
                       f"नकदी और अपेक्षित वसूली {available} हैं। इस हफ्ते {due} देय हैं। अनुमानित कमी {gap} है।",
                       f"ನಗದು ಮತ್ತು ನಿರೀಕ್ಷಿತ ವಸೂಲಿ {available}. ಈ ವಾರ {due} ಪಾವತಿಸಬೇಕು. ಅಂದಾಜು ಕೊರತೆ {gap}.",
                       f"Cash aur expected payments mila kar {available} hain. Is hafte {due} due hain, toh estimated gap {gap} hai.")
        if lang == "Hinglish":
            return f"Abhi cash {cash} hai. Is hafte {due} due hain aur estimated gap {gap} hai."
    if key == "recovery":
        if topic == "conditional":
            extra, balance = money(data["potential_paise"]), money(data["conditional_paise"])
            return say(f"If you collect the additional {extra}, your projected seven-day balance is {balance}.",
                       f"अगर अतिरिक्त {extra} मिलें तो सात दिन बाद अनुमानित शेष {balance} होगा।",
                       f"ಹೆಚ್ಚುವರಿ {extra} ಬಂದರೆ ಏಳು ದಿನಗಳ ನಂತರ ಅಂದಾಜು ಶಿಲ್ಕು {balance}.",
                       f"Agar extra {extra} recover ho jaaye, toh saat din baad estimated balance {balance} hoga.")
        total = money(data["outstanding_paise"])
        first = data["priorities"][0] if data["priorities"] else None
        if first and re.search("contact|first|remind|priority|पहले|ಮೊದಲು", q.lower()):
            name = first.customer_name
            return say(f"I suggest contacting {name} first.", f"पहले {name} से संपर्क करें।",
                       f"ಮೊದಲು {name} ಅವರನ್ನು ಸಂಪರ್ಕಿಸಿ.", f"Pehle {name} ko contact karein.")
        return say(f"Customers owe you {total}.", f"ग्राहकों पर {total} बकाया है।",
                   f"ಗ್ರಾಹಕರಿಂದ ಬರಬೇಕಾದ ಬಾಕಿ {total}.", f"Customers se {total} abhi baaki hai.")
    if key == "reconciliation":
        amount = money(data["report"].discrepancy_paise)
        return say(f"The settlement difference is {amount}.", f"निपटान का अंतर {amount} है।",
                   f"ಇತ್ಯರ್ಥದ ವ್ಯತ್ಯಾಸ {amount}.", f"Settlement mein {amount} ka difference hai.")
    if key == "growth":
        delta = money(data["current"].total_revenue_paise - data["previous"].total_revenue_paise)
        return say(f"Sales changed by {delta} compared with the previous 30 days.",
                   f"पिछले 30 दिनों की तुलना में बिक्री में {delta} का बदलाव है।",
                   f"ಹಿಂದಿನ 30 ದಿನಗಳಿಗೆ ಹೋಲಿಸಿದರೆ ಮಾರಾಟದ ಬದಲಾವಣೆ {delta}.",
                   f"Pichhle 30 din ke comparison mein sales ka change {delta} hai.")
    if key == "security" and lang == "Hinglish":
        return "Sirf screenshot se payment confirm nahi hoti. Ledger mein amount aur reference check karein."
    if key == "finance" and topic == "summary":
        closing = money(data["month"].projected_closing_balance_paise)
        return say(f"Your projected balance in 30 days is {closing}.",
                   f"30 दिन बाद अनुमानित शेष {closing} होगा।",
                   f"30 ದಿನಗಳ ನಂತರ ಅಂದಾಜು ಶಿಲ್ಕು {closing}.", f"30 din baad estimated balance {closing} hai.")
    return agents.explain(key, data, lang)


def spoken_text(text, language, references=False):
    """Speak exact integer groups, never round currency through floats."""
    from datetime import date
    crore, lakh, thousand, rupees, paise, minus = {
        "English": ("crore", "lakh", "thousand", "rupees", "paise", "minus"),
        "Hindi": ("करोड़", "लाख", "हज़ार", "रुपये", "पैसे", "माइनस"),
        "Hinglish": ("crore", "lakh", "hazaar", "rupaye", "paise", "minus"),
        "Kannada": ("ಕೋಟಿ", "ಲಕ್ಷ", "ಸಾವಿರ", "ರೂಪಾಯಿ", "ಪೈಸೆ", "ಮೈನಸ್"),
    }[language]

    def amount(match):
        value = int(match[2].replace(",", ""))
        parts = [minus] if match[1] else []
        for divisor, unit in ((10000000, crore), (100000, lakh), (1000, thousand)):
            count, value = divmod(value, divisor)
            if count:
                parts.extend([str(count), unit])
        if value or not any(word.isdigit() for word in parts):
            parts.append(str(value))
        parts.append(rupees)
        fraction = int(match[3] or 0)
        if fraction:
            parts.extend([str(fraction), paise])
        return " ".join(parts)

    def calendar(match):
        try:
            day = date.fromisoformat(match[0])
        except ValueError:
            return match[0]
        months = {
            "Kannada": "ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಮೇ ಜೂನ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್",
            "Hindi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर",
        }.get(language, "January February March April May June July August September October November December")
        return f"{day.day} {months.split()[day.month-1]} {day.year}"

    if not references:
        text = re.sub(r"\b(?:[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}|(?:DEMO|INV|UTR|TXN)[-_][\w-]+)\b", "", text, flags=re.I)
        text = re.sub(r"(?m)^.*→.*$", "", text)
    text = re.sub(r"\b\d{4}-\d\d-\d\d\b", calendar, text)
    text = re.sub(r"₹(-?)(\d+(?:,\d+)*)(?:\.(\d{2}))?", amount, text)
    return " ".join(text.replace(" · ", ". ").split())
