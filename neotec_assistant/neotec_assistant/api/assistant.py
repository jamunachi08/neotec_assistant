# Copyright (c) 2026, Neotec Integrated Solution
# Neotec Assistant — conversational intake. Turns a chat message (web/WhatsApp) into a
# draft CRM Lead using the configured LLM. Standalone: own settings, no Insight dependency.
from __future__ import annotations

import json
import re

import frappe
from frappe import _

_FIELDS = ("lead_name", "company_name", "email_id", "mobile_no", "requirement")


def _settings():
    return frappe.get_single("Assistant Settings")


<<<<<<< HEAD
def _complete(messages, temperature=0.1, json_mode=False):
=======
def _complete(messages, temperature=0.1):
>>>>>>> 873216d0c84ff3cea259042177dbcfecb47ece6c
    s = _settings()
    if not s.ai_endpoint:
        return None
    import requests
    headers = {"Content-Type": "application/json"}
<<<<<<< HEAD
    # Local backends (Ollama, llama.cpp, vLLM, LM Studio) require no key —
    # only attach an Authorization header when one is actually configured.
=======
>>>>>>> 873216d0c84ff3cea259042177dbcfecb47ece6c
    key = s.get_password("ai_api_key") if s.ai_api_key else None
    if key:
        headers["Authorization"] = f"Bearer {key}"
    endpoint = s.ai_endpoint.rstrip("/") + "/chat/completions"
<<<<<<< HEAD
    payload = {
        "model": s.ai_model or "qwen2.5",
        "messages": messages,
        "stream": False,
        "temperature": temperature,
    }
    # JSON mode is honoured by Ollama's OpenAI-compatible endpoint and most local
    # servers; it markedly improves field extraction reliability on smaller
    # local models that otherwise wrap output in prose or markdown fences.
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        timeout = int(s.ai_timeout or 120)
    except Exception:
        timeout = 120
    try:
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=timeout)
=======
    payload = {"model": s.ai_model or "llama3", "messages": messages, "stream": False, "temperature": temperature}
    try:
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=60)
>>>>>>> 873216d0c84ff3cea259042177dbcfecb47ece6c
        resp.raise_for_status()
        data = resp.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "") if isinstance(data, dict) else ""
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Neotec Assistant · _complete")
        return None


def _json_from(text):
    if not text:
        return {}
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except Exception:
        return {}


def _extract_lead(message, prior):
    sys = (
        "You capture sales enquiries. From the user's message, extract a JSON object with keys: "
        "lead_name (person's full name), company_name, email_id, mobile_no, requirement. "
        "Use null for anything not present. Respond with JSON only."
    )
    out = _complete([
        {"role": "system", "content": sys},
        {"role": "user", "content": f"Known so far: {json.dumps(prior)}\nNew message: {message}"},
<<<<<<< HEAD
    ], json_mode=True)
=======
    ])
>>>>>>> 873216d0c84ff3cea259042177dbcfecb47ece6c
    data = _json_from(out)
    merged = dict(prior or {})
    for k in _FIELDS:
        v = data.get(k)
        if v and str(v).strip() and str(v).lower() != "null":
            merged[k] = str(v).strip()
    if "email_id" not in merged:
        em = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", message)
        if em:
            merged["email_id"] = em.group(0)
    if "mobile_no" not in merged:
        ph = re.search(r"(\+?\d[\d\s-]{7,}\d)", message)
        if ph:
            merged["mobile_no"] = ph.group(1).strip()
    return merged


def _reply(text_en, lang):
    if lang != "ar":
        return text_en
    out = _complete([
        {"role": "system", "content": "Translate to natural Arabic. Reply with the translation only."},
        {"role": "user", "content": text_en},
    ], temperature=0)
    return out or text_en


def _get_convo(session, channel):
    name = frappe.db.get_value("Assistant Conversation", {"session": session, "status": ["!=", "Closed"]}, "name") if session else None
    if name:
        return frappe.get_doc("Assistant Conversation", name)
    doc = frappe.new_doc("Assistant Conversation")
    doc.session = session or frappe.generate_hash(length=12)
    doc.channel = channel or "web"
    doc.status = "Collecting"
    doc.intent = "lead_capture"
    doc.transcript = "[]"
    doc.partial_data = "{}"
    doc.insert(ignore_permissions=True)
    return doc


def _log(doc, role, text):
    try:
        tr = json.loads(doc.transcript or "[]")
    except Exception:
        tr = []
    tr.append({"role": role, "text": text})
    doc.transcript = json.dumps(tr[-50:], ensure_ascii=False)


def _create_lead(data, s):
    lead = frappe.new_doc("Lead")
    lead.lead_name = data.get("lead_name")
    if data.get("company_name"):
        lead.company_name = data["company_name"]
    if data.get("email_id"):
        lead.email_id = data["email_id"]
    if data.get("mobile_no"):
        lead.mobile_no = data["mobile_no"]
    if s.lead_source and frappe.db.exists("Lead Source", s.lead_source):
        lead.source = s.lead_source
    lead.insert(ignore_permissions=True)
    if data.get("requirement"):
        lead.add_comment("Comment", _("Enquiry: ") + data["requirement"])
    if int(s.auto_submit or 0) and lead.meta.is_submittable and lead.docstatus == 0:
        try:
            lead.submit()
        except Exception:
            pass
    return lead.name


@frappe.whitelist(allow_guest=True)
def chat(message=None, session=None, channel="web", token=None, lang=None):
    """Public, token-secured conversational intake. Returns {reply, session, created, lead}."""
    s = _settings()
    if not s.enabled:
        return {"reply": _("The assistant is currently disabled."), "session": session}
    expected = s.get_password("channel_token") if s.channel_token else None
    if expected and token != expected:
        frappe.throw(_("Invalid channel token."), frappe.PermissionError)

    lang = lang or s.language or "en"
    message = (message or "").strip()
    doc = _get_convo(session, channel)
    if not message:
        return {"reply": s.welcome_message or _("How can I help?"), "session": doc.session}

    _log(doc, "user", message)
    try:
        prior = json.loads(doc.partial_data or "{}")
    except Exception:
        prior = {}
    data = _extract_lead(message, prior)
    doc.partial_data = json.dumps(data, ensure_ascii=False)

    created, lead_name = False, None
    have_contact = bool(data.get("email_id") or data.get("mobile_no"))
    if data.get("lead_name") and have_contact and doc.status != "Created":
        lead_name = _create_lead(data, s)
        doc.created_doctype, doc.created_docname = "Lead", lead_name
        doc.status, doc.title, created = "Created", data.get("lead_name"), True
        reply = _reply("Thank you! I've logged your enquiry and our team will reach out shortly. Reference: " + lead_name, lang)
    else:
        missing = []
        if not data.get("lead_name"):
            missing.append("your name")
        if not have_contact:
            missing.append("an email or phone number")
        reply = _reply(("Could you share " + " and ".join(missing) + "? Then I'll register your enquiry.")
                       if missing else "Got it — anything else about your requirement?", lang)

    _log(doc, "assistant", reply)
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"reply": reply, "session": doc.session, "created": created, "lead": lead_name}


@frappe.whitelist()
def recent_conversations(limit=20):
    if not frappe.has_permission("Assistant Conversation", "read"):
        frappe.throw(_("Not permitted."))
    return frappe.get_all("Assistant Conversation",
                          fields=["name", "session", "channel", "status", "intent", "title",
                                  "created_doctype", "created_docname", "modified"],
                          order_by="modified desc", limit_page_length=int(limit))
