# Neotec Assistant

A standalone Frappe app that adds a conversational intake bot to ERPNext.
It turns a natural-language message (web chat widget or WhatsApp) into a **draft CRM Lead**
using your configured LLM endpoint.

- Public, token-secured webhook: `assistant.chat`
- Admin via Frappe Desk: **Assistant Settings** (single) + **Assistant Conversation** (log)
- Embeddable web widget at `/neotalk`
- WhatsApp: point your provider's inbound webhook at `assistant.chat` with `channel=whatsapp`

Install:
```
bench get-app neotec_assistant /path/to/neotec_assistant
bench --site <site> install-app neotec_assistant
```
Then set the LLM endpoint + a Channel Token in **Assistant Settings**.
