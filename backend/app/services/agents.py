"""Deterministic financial analysis for the dated synthetic workspace."""
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select

from app.models import (ApprovalRequest, Customer, PaymentPromise, PaymentReceipt,
                        SecurityAlert, SupplierBill)
from app.services.approvals import create_approval_request
from app.services.finance import get_financial_summary, get_invoice_balances
from app.services.growth import get_growth_analytics
from app.services.reconciliation import get_reconciliation_summary
from app.services.recovery import create_reminder_draft, list_recovery_candidates
from app.services.security import review_receipt_claim, get_security_summary

DAY = date(2026, 12, 13)
START = DAY - timedelta(days=29)
NAMES = dict(finance="Finance Manager", recovery="Payment Recovery",
             reconciliation="Payment Reconciliation", security="Payment Security",
             growth="Business Growth Advisor", voice="Multilingual Voice Assistant")


def rows(db, mid, model, *fields):
    return [dict(r) for r in db.execute(select(*(getattr(model, f) for f in fields))
            .where(model.merchant_id == mid)).mappings()]


def summary(db, mid, days=7, start=START, end=DAY):
    return get_financial_summary(db, mid, period_start=start, period_end=end,
                                 as_of=DAY, forecast_days=days)


def finance(db, mid):
    return dict(week=summary(db, mid), month=summary(db, mid, 30),
                bills=rows(db, mid, SupplierBill, "id", "due_at", "amount_paise", "status"))


def recovery(db, mid):
    f = summary(db, mid)
    return dict(priorities=list_recovery_candidates(db, mid, as_of=DAY),
                promises=rows(db, mid, PaymentPromise, "id", "invoice_id", "promised_for",
                              "promised_amount_paise", "status", "notes"),
                outstanding_paise=f.receivables_paise, potential_paise=f.potential_recovery_paise,
                conditional_paise=f.projected_closing_balance_paise + f.potential_recovery_paise)


def reminder(db, mid, run, invoice_id: UUID, language):
    key = f"demo-reminder:{invoice_id}:{language}:{DAY}"
    approval = db.scalar(select(ApprovalRequest).where(
        ApprovalRequest.merchant_id == mid, ApprovalRequest.idempotency_key == key))
    if not approval:
        action = create_reminder_draft(db, mid, invoice_id)
        name = db.scalar(select(Customer.name).where(Customer.merchant_id == mid,
                                                      Customer.id == action.customer_id))
        balance = next(i for i in get_invoice_balances(db, mid, as_of=DAY) if i.invoice_id == invoice_id)
        label = {"English": "Please review the outstanding amount", "Hindi": "कृपया बकाया राशि देखें",
                 "Kannada": "ದಯವಿಟ್ಟು ಬಾಕಿ ಮೊತ್ತವನ್ನು ಪರಿಶೀಲಿಸಿ"}[language]
        action.content_preview = (f"Synthetic demo · Unsent · {name}, {label} "
                                  f"({balance.invoice_number}) {money(balance.outstanding_paise)}")
        approval = create_approval_request(db, mid, action_type="reminder", requester_type="agent",
            requesting_agent_run_id=run.id, idempotency_key=key,
            action_payload=dict(draft_id=str(action.id), invoice_id=str(invoice_id),
                                preview=action.content_preview, language=language))
    return dict(approval_id=approval.id, status=approval.status, **approval.action_payload)


def security(db, mid):
    receipts = rows(db, mid, PaymentReceipt, "id", "extracted_reference", "extracted_amount_paise")
    refs = Counter(r["extracted_reference"] for r in receipts if r["extracted_reference"])
    for r in receipts:
        r.update(repeated=refs[r["extracted_reference"]] > 1,
                 review=review_receipt_claim(db, mid, r["id"]))
    return dict(receipts=receipts, summary=get_security_summary(db, mid),
                alerts=rows(db, mid, SecurityAlert, "id", "receipt_id", "alert_type", "severity", "status"))


def comparison_periods(db, mid):
    # Use the same P&L rules as Finance for every window. Do not sum forecasts.
    month_end = DAY.replace(day=1) - timedelta(days=1)
    prior_end = month_end.replace(day=1) - timedelta(days=1)
    windows = [
        (DAY - timedelta(days=6), DAY),
        (DAY - timedelta(days=13), DAY - timedelta(days=7)),
        (START, DAY),
        (START - timedelta(days=30), START - timedelta(days=1)),
        (month_end.replace(day=1), month_end),
        (prior_end.replace(day=1), prior_end),
    ]
    results = []
    for start, end in windows:
        f = summary(db, mid, start=start, end=end)
        results.append(dict(start=start, end=end, revenue_paise=f.revenue_paise,
                            expenses_paise=f.operating_expenses_paise,
                            profit_paise=None if f.uncosted_item_count else f.net_operating_profit_paise))
    return results


def growth(db, mid):
    def period(offset):
        delta = timedelta(days=offset)
        return get_growth_analytics(db, mid, period_start=START-delta, period_end=DAY-delta)

    now, previous = period(0), period(30)
    # Seed SKUs encode category as DEMO-<merchant>-CATnn-Pnnn.
    categories = {p.product_id: p.sku.split("-")[2] for p in (*now.product_performance, *previous.product_performance)
                  if p.sku and "-CAT" in p.sku and len(p.sku.split("-")) >= 4}

    def totals(report):
        result = Counter()
        for p in report.product_performance:
            result[categories.get(p.product_id) or "Other"] += p.revenue_paise
        return result

    current, prior = totals(now), totals(previous)
    declining = {k: prior[k]-current[k] for k in prior if prior[k] > current[k]}
    products = [p for p in now.product_performance if p.revenue_paise and p.gross_profit_paise is not None]
    leader = max(products, key=lambda p: p.units_sold, default=None)
    low = leader and any(leader.gross_profit_paise * p.revenue_paise <
                         p.gross_profit_paise * leader.revenue_paise for p in products)
    counts = Counter(i.customer_id for i in get_invoice_balances(db, mid, as_of=DAY)
                     if START <= i.issued_on <= DAY and i.status != "cancelled")
    return dict(current=now, previous=previous, declining_paise=declining,
                periods=comparison_periods(db, mid),
                volume_leader_below_best_margin=leader.name if low else None,
                repeat_customers=sum(n > 1 for n in counts.values()), top_customers=counts.most_common(5),
                expense_change_paise=sum(x.amount_paise for x in now.operating_expenses_by_category)
                - sum(x.amount_paise for x in previous.operating_expenses_by_category))


def reconciliation(db, mid):
    return dict(report=get_reconciliation_summary(db, mid))


AGENTS = {fn.__name__: fn for fn in (finance, recovery, reconciliation, security, growth)}


def money(paise):
    return f"₹{Decimal(paise)/100:,.2f}"


def classify(question):
    q = question.lower()
    keywords = {
        "finance": "cash munafa munapha profit kharcha kitna shortage forecast revenue expense obligation balance supplier bills p&l नकद नकदी कमी मुनाफ खर्च लाभ हफ्त ಹಣ ಕೊರತೆ ಲಾಭ ಖರ್ಚು ವಾರ ನಗದು",
        "recovery": "recover baki bakaya udhaar paisa overdue collect due remind promise invoice customer receivable follow बकाया वसूली उधार चालान ಬಾಕಿ ವಸೂಲಿ ಜ್ಞಾಪನೆ",
        "security": "verify security claim receipt fraud screenshot suspicious duplicate proof भुगतान रसीद धोखा ಪಾವತಿ ರಸೀದಿ ವಂಚನೆ",
        "reconciliation": "reconcil settle discrepancy deposit payout मिलान निपटान सेटल ಹೊಂದಾಣಿಕೆ ಇತ್ಯರ್ಥ ಸೆಟಲ್",
        "growth": "growth grown margin product sales trend performance weekly monthly repeat वृद्धि ಆದಾಯ बिक्री उत्पाद बढ़ ಬೆಳವಣಿಗೆ ಮಾರಾಟ ಉತ್ಪನ್ನ",
    }
    selected = [key for key, words in keywords.items() if any(w in q for w in words.split())]
    if "week" in q and not selected:
        selected.append("finance")
    if "payment" in q and not selected:
        selected.append("security")
    return selected


def cash_explanation(data, language):
    f = data["week"]
    available = money(f.cash_balance_paise + f.expected_receipts_paise)
    due = money(f.upcoming_obligations_paise)
    return {
        "English": f"Cash plus expected receipts totals {available} against {due} due this week.",
        "Hindi": f"नकदी और अपेक्षित वसूली का योग {available} है। इस सप्ताह {due} देय हैं।",
        "Kannada": f"ನಗದು ಮತ್ತು ನಿರೀಕ್ಷಿತ ವಸೂಲಿ ಒಟ್ಟು {available}. ಈ ವಾರ ಪಾವತಿಸಬೇಕಾದ ಮೊತ್ತ {due}.",
    }[language]


def explain(key, data, language):
    def t(en, hi, kn):
        return {"English": en, "Hindi": hi, "Kannada": kn}[language]

    if key == "finance":
        f = data["week"]
        labels = t("Cash|7-day expected|Due|7-day gap|30-day closing|30-day revenue|Operating expenses|Profit",
                   "नकदी|अपेक्षित|देय|7 दिन की कमी|30 दिन का शेष|राजस्व|खर्च|लाभ",
                   "ನಗದು|ನಿರೀಕ್ಷೆ|ಪಾವತಿಸಬೇಕಾದದ್ದು|7 ದಿನದ ಕೊರತೆ|30 ದಿನದ ಶಿಲ್ಕು|ಆದಾಯ|ಖರ್ಚು|ಲಾಭ")
        values = (f.cash_balance_paise, f.expected_receipts_paise, f.upcoming_obligations_paise,
                  f.projected_shortage_paise, data["month"].projected_closing_balance_paise,
                  f.revenue_paise, f.operating_expenses_paise, f.net_operating_profit_paise)
        tip = t("Review due dates before committing cash.", "देय तिथियाँ जाँचें।", "ಪಾವತಿ ದಿನಾಂಕ ಪರಿಶೀಲಿಸಿ.")
        return " · ".join(f"{k} {money(v)}" for k,v in zip(labels.split("|"), values)) + (" " + tip if values[3] else "")
    if key == "recovery":
        first = data["priorities"][0] if data["priorities"] else None
        priority = (t("Review first", "पहले जाँचें", "ಮೊದಲು ಪರಿಶೀಲಿಸಿ") + " · " +
                    first.customer_name + " · " + first.invoice_number + " · " +
                    money(first.outstanding_paise)) if first else ""
        return (t("Outstanding", "बकाया", "ಬಾಕಿ") + " " + money(data["outstanding_paise"]) + ". "
                + t("Possible extra recovery, uncertain", "संभावित वसूली, निश्चित नहीं", "ಸಂಭಾವ್ಯ ವಸೂಲಿ, ಖಚಿತವಲ್ಲ")
                + " " + money(data["potential_paise"]) + ". "
                + t("Only if collected, 7-day balance", "वसूली होने पर ही शेष", "ವಸೂಲಾದರೆ ಮಾತ್ರ ಶಿಲ್ಕು")
                + " " + money(data["conditional_paise"]) + (" · " + priority if priority else ""))
    if key == "reconciliation":
        issue = max(data["report"].exceptions, key=lambda x: abs(x.difference_paise or 0), default=None)
        ref = (" · " + str(issue.provider_reference or issue.transaction_id)) if issue else ""
        return t("Compare missing or delayed settlements with ledger references. Variance",
                 "निपटान का मिलान करें। अंतर", "ಇತ್ಯರ್ಥ ಪರಿಶೀಲಿಸಿ. ವ್ಯತ್ಯಾಸ") + " " + money(data["report"].discrepancy_paise) + ref
    if key == "security":
        missing = [money(r["extracted_amount_paise"]) for r in data["receipts"]
                   if r["review"].review_result == "no_ledger_match" and r["extracted_amount_paise"]]
        return t("Screenshots cannot prove payment. No demo match", "स्क्रीनशॉट प्रमाण नहीं। मिलान नहीं",
                 "ಚಿತ್ರ ಪುರಾವೆಯಲ್ಲ. ಹೊಂದಾಣಿಕೆ ಇಲ್ಲ") + " · " + (", ".join(missing) or "—")
    periods = data["periods"]
    def profit(row):
        return money(row["profit_paise"]) if row["profit_paise"] is not None else "—"
    costs = t("Operating profit", "परिचालन लाभ", "ನಿರ್ವಹಣಾ ಲಾಭ")
    trend = " · ".join(f"{periods[i]['start']} → {periods[i]['end']} {profit(periods[i])}"
                       for i in (1, 0, 3, 2, 5, 4))
    leader = data["volume_leader_below_best_margin"]
    change = data["current"].total_revenue_paise - data["previous"].total_revenue_paise
    return (t("30-day sales change", "30 दिन की बिक्री में बदलाव", "30 ದಿನದ ಮಾರಾಟ ಬದಲಾವಣೆ")
            + " " + money(change) + " · " + t("Expense change", "खर्च में बदलाव", "ಖರ್ಚಿನ ಬದಲಾವಣೆ")
            + " " + money(data["expense_change_paise"]) +
            (t(" · Review volume leader’s margin ", " · मार्जिन जाँचें ", " · ಲಾಭಾಂಶ ಪರಿಶೀಲಿಸಿ ") + leader if leader else "")
            + "\n" + costs + " · " + trend + " · " +
            t("Repeat customers", "नियमित ग्राहक", "ಮತ್ತೆ ಬಂದ ಗ್ರಾಹಕರು") + " " + str(data["repeat_customers"]))


def recommendation(theme, findings, language):
    """Only present advice when its supporting observation was actually returned."""
    tips = {
        "collections": (findings.get("recovery", {}).get("potential_paise", 0) > 0,
            "Review overdue invoices and request approval before following up.",
            "बकाया चालान जाँचें और संपर्क करने से पहले अनुमति लें।",
            "ಬಾಕಿ ಬಿಲ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಸಂಪರ್ಕಿಸುವ ಮೊದಲು ಅನುಮತಿ ಪಡೆಯಿರಿ."),
        "obligations": (findings.get("finance", {}).get("week", {}).get("projected_shortage_paise", 0) > 0,
            "Expected receipts leave a gap. Discuss due dates with suppliers before relying on recovery.",
            "अपेक्षित राशि कम है। वसूली पर निर्भर होने से पहले आपूर्तिकर्ता से तारीख पर बात करें।",
            "ನಿರೀಕ್ಷಿತ ಹಣ ಸಾಲದು. ವಸೂಲಿಗೆ ಮುನ್ನ ಪೂರೈಕೆದಾರರೊಂದಿಗೆ ದಿನಾಂಕ ಚರ್ಚಿಸಿ."),
        "margin": (findings.get("growth", {}).get("volume_leader_below_best_margin"),
            "Your volume leader has a lower margin than another product. Review its input costs.",
            "सबसे अधिक बिकने वाले उत्पाद का मार्जिन कम है। लागत जाँचें।",
            "ಹೆಚ್ಚು ಮಾರಾಟವಾದ ಉತ್ಪನ್ನದ ಲಾಭಾಂಶ ಕಡಿಮೆ ಇದೆ. ವೆಚ್ಚ ಪರಿಶೀಲಿಸಿ."),
        "evidence": ("security" in findings or "reconciliation" in findings,
            "Compare the provider reference and amount before treating a payment as received.",
            "भुगतान मानने से पहले संदर्भ और राशि का मिलान करें।",
            "ಪಾವತಿಯನ್ನು ಸ್ವೀಕರಿಸುವ ಮೊದಲು ಉಲ್ಲೇಖ ಮತ್ತು ಮೊತ್ತ ಪರಿಶೀಲಿಸಿ."),
    }
    if theme in tips and tips[theme][0]:
        return tips[theme][{"English": 1, "Hindi": 2, "Kannada": 3}[language]]
    return None
