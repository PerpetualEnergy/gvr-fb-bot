import os
import json
import requests
from flask import Flask, request

app = Flask(__name__)

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN")
CALENDLY_LINK = "https://calendly.com/texasrealtorjose"

sessions = {}

def send_message(recipient_id, text):
    params = {"access_token": PAGE_ACCESS_TOKEN}
    headers = {"Content-Type": "application/json"}
    data = json.dumps({
        "recipient": {"id": recipient_id},
        "message": {"text": text}
    })
    requests.post(
        "https://graph.facebook.com/v18.0/me/messages",
        params=params, headers=headers, data=data
    )

def send_quick_replies(recipient_id, text, replies):
    quick_replies = [
        {"content_type": "text", "title": r, "payload": r.upper().replace(" ", "_")}
        for r in replies
    ]
    params = {"access_token": PAGE_ACCESS_TOKEN}
    headers = {"Content-Type": "application/json"}
    data = json.dumps({
        "recipient": {"id": recipient_id},
        "message": {"text": text, "quick_replies": quick_replies}
    })
    requests.post(
        "https://graph.facebook.com/v18.0/me/messages",
        params=params, headers=headers, data=data
    )

def get_state(sender_id):
    return sessions.get(sender_id, {}).get("state", "start")

def get_data(sender_id):
    return sessions.get(sender_id, {})

def set_state(sender_id, state, extra={}):
    current = sessions.get(sender_id, {})
    sessions[sender_id] = {**current, **extra, "state": state}

def handle_message(sender_id, text):
    state = get_state(sender_id)
    data = get_data(sender_id)
    t = text.strip().lower()

    if state == "start":
        send_message(sender_id,
            "Hey! Welcome to Golden Valley Real Estate! "
            "Bienvenido/a a Golden Valley Real Estate!\n\n"
            "I'm Jose's virtual assistant - Soy el asistente virtual de Jose Reyna, "
            "Texas REALTOR in the Rio Grande Valley. "
            "Let's find your perfect property! Vamos a encontrar tu propiedad ideal!"
        )
        send_quick_replies(sender_id,
            "What would you like to do? / Que deseas hacer?",
            ["Buy / Comprar", "Sell / Vender", "Just Looking"]
        )
        set_state(sender_id, "ask_intent")

    elif state == "ask_intent":
        set_state(sender_id, "ask_area", {"intent": text})
        if "buy" in t or "compr" in t:
            send_message(sender_id,
                "Great! Let's find you the perfect property in the RGV!\n"
                "Excelente! Vamos a encontrarte la propiedad perfecta en el Valle!"
            )
        elif "sell" in t or "vend" in t:
            send_message(sender_id,
                "Perfect! Let's get your property sold fast!\n"
                "Perfecto! Vamos a vender tu propiedad rapido!"
            )
        else:
            send_message(sender_id,
                "No problem! Let me show you what's available in the Valley.\n"
                "Sin problema! Dejame mostrarte lo disponible en el Valle."
            )
        send_message(sender_id,
            "What city or area are you interested in?\n"
            "En que ciudad o area estas interesado/a?\n\n"
            "(e.g. Donna, Weslaco, McAllen, Mission, Edinburg, Pharr, San Juan, Alamo...)"
        )

    elif state == "ask_area":
        set_state(sender_id, "ask_type", {"area": text})
        send_quick_replies(sender_id,
            "What type of property? / Que tipo de propiedad?",
            ["Residential / Residencial", "Land / Terreno", "Both / Ambos"]
        )

    elif state == "ask_type":
        set_state(sender_id, "ask_budget", {"prop_type": text})
        send_quick_replies(sender_id,
            "What is your budget? / Cual es tu presupuesto?",
            ["Under $100K", "$100K-$200K", "$200K-$350K", "$350K+"]
        )

    elif state == "ask_budget":
        set_state(sender_id, "ask_timeline", {"budget": text})
        send_quick_replies(sender_id,
            "How soon are you looking to move? / Que tan pronto quieres actuar?",
            ["ASAP", "1-3 Months", "3-6 Months", "Just Exploring"]
        )

    elif state == "ask_timeline":
        intent = data.get("intent", "").lower()
        if "sell" in intent or "vend" in intent:
            set_state(sender_id, "offer_booking", {"timeline": text})
            _offer_booking(sender_id, {**data, "timeline": text})
        else:
            set_state(sender_id, "ask_finance", {"timeline": text})
            send_quick_replies(sender_id,
                "Are you pre-approved or paying cash?\n"
                "Estas pre-aprobado/a o pagas en efectivo?",
                ["Pre-Approved", "Cash / Efectivo", "Not Yet / Todavia No"]
            )

    elif state == "ask_finance":
        set_state(sender_id, "offer_booking", {"finance": text})
        _offer_booking(sender_id, {**data, "finance": text})

    elif state == "offer_booking":
        if any(w in t for w in ["yes", "book", "schedule", "sure", "si", "agendar", "ok", "okay", "now"]):
            send_message(sender_id,
                "Awesome! Jose is looking forward to meeting you!\n"
                "Excelente! Jose tiene muchas ganas de conocerte!\n\n"
                "Book your FREE consultation here / Agenda tu consulta GRATUITA aqui:\n"
                f"{CALENDLY_LINK}\n\n"
                "He will confirm your appointment shortly!\n"
                "El confirmara tu cita muy pronto! Talk soon!"
            )
        else:
            send_message(sender_id,
                "No worries! Whenever you are ready, Jose is here to help.\n"
                "Sin problema! Cuando estes listo/a, Jose esta aqui para ayudarte.\n\n"
                f"You can always book here: {CALENDLY_LINK}"
            )
        set_state(sender_id, "done")

    elif state == "done":
        set_state(sender_id, "start")
        handle_message(sender_id, text)

def _offer_booking(sender_id, data):
    area = data.get("area", "N/A")
    budget = data.get("budget", "N/A")
    tline = data.get("timeline", "N/A")
    intent = data.get("intent", "N/A")
    ptype = data.get("prop_type", "N/A")
    fin = data.get("finance", "")

    summary = (
        "Here is a summary of what you shared:\n"
        "Aqui un resumen de lo que compartiste:\n\n"
        f"  Looking to / Busca: {intent}\n"
        f"  Area: {area}\n"
        f"  Property type: {ptype}\n"
        f"  Budget / Presupuesto: {budget}\n"
        f"  Timeline / Tiempo: {tline}\n"
        + (f"  Financing: {fin}\n" if fin else "")
    )
    send_message(sender_id, summary)
    send_quick_replies(sender_id,
        "Would you like to schedule a FREE consultation with Jose?\n"
        "Te gustaria agendar una consulta GRATUITA con Jose?",
        ["Yes, Book Now!", "Maybe Later"]
    )

@app.route("/webhook", methods=["GET"])
def verify():
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if token == VERIFY_TOKEN:
        return challenge, 200
    return "Forbidden", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    if data.get("object") == "page":
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender_id = event["sender"]["id"]
                if "message" in event and not event["message"].get("is_echo"):
                    msg = event["message"]
                    text = msg.get("text") or ""
                    if text:
                        handle_message(sender_id, text)
    return "OK", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
