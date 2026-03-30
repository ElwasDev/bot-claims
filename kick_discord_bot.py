import websocket
import json
import requests
import threading
import time
import re
from datetime import datetime

# ============================================================
#  CONFIGURACIÓN
# ============================================================

KICK_CHANNEL = "IvannLuck"
BOTRIX_USERNAME = "botrix"

PALABRAS_CLAVE = ["canjeó", "canjear", "rango", "redeem", "redeemed", "ha canjeado", "canjeo", "claimed", "reclamó", "gracias por canjear"]

DISCORD_WEBHOOK_URL = "https://discord.com/api/webhooks/1488263214398701648/WF8ckePLKPkRTsagteQ9aCjG50ClpufYiY2nskLYEhT-QqNZARljbv7D3dNoHRhbhEN6"

CHATROOM_ID_MANUAL = 74517569

# ============================================================

KICK_WS_URL = "wss://ws-us2.pusher.com/app/32cbd69e4b950bf97679?protocol=7&client=js&version=8.4.0-rc2&flash=false"


def es_mensaje_de_canje(username: str, mensaje: str) -> bool:
    es_botrix = username.lower() == BOTRIX_USERNAME.lower()
    tiene_palabra_clave = any(p.lower() in mensaje.lower() for p in PALABRAS_CLAVE)
    return es_botrix and tiene_palabra_clave


def extraer_usuario(contenido: str) -> str:
    match = re.search(r'@(\w+)', contenido)
    if match:
        return "@" + match.group(1)
    return "Desconocido"


def extraer_item(contenido: str) -> str:
    match = re.search(r'canjear\s+(.+?)\s*@', contenido, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    match = re.search(r'rango\s+(.+?)\s*@', contenido, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return "Desconocido"


def enviar_a_discord(usuario_canjeador: str, item: str, mensaje_completo: str):
    hora = datetime.now().strftime("%I:%M %p")
    fecha = datetime.now().strftime("%d/%m/%Y")
    embed = {
        "embeds": [{
            "title": "🛒 ¡Nuevo canje en la tienda!",
            "color": 0x00FF7F,
            "fields": [
                {"name": "👤 Usuario", "value": f"`{usuario_canjeador}`", "inline": True},
                {"name": "🎁 Item", "value": f"`{item}`", "inline": True},
                {"name": "⏰ Hora", "value": f"`{hora}`", "inline": True},
                {"name": "📅 Fecha", "value": f"`{fecha}`", "inline": True},
                {"name": "💬 Mensaje de BotRix", "value": f"```{mensaje_completo[:500]}```", "inline": False}
            ],
            "footer": {"text": f"Kick • {KICK_CHANNEL}"}
        }]
    }
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=embed)
        if response.status_code == 204:
            print(f"✅ Notificación enviada a Discord — {usuario_canjeador} canjeó: {item}")
        else:
            print(f"❌ Error Discord: {response.status_code} — {response.text}")
    except Exception as e:
        print(f"❌ Error de conexión con Discord: {e}")


def on_message(ws, raw_message):
    try:
        data = json.loads(raw_message)
        event = data.get("event", "")

        if event == "pusher:connection_established":
            cid = CHATROOM_ID_MANUAL
            channel_name = f"chatrooms.{cid}.v2"
            ws.send(json.dumps({"event": "pusher:subscribe", "data": {"auth": "", "channel": channel_name}}))
            print(f"✅ Suscrito al chat — Canal: {KICK_CHANNEL} (ID: {cid})")
            return

        if event == "App\\Events\\ChatMessageEvent":
            mensaje_data = json.loads(data.get("data", "{}"))
            username = mensaje_data.get("sender", {}).get("username", "")
            contenido = mensaje_data.get("content", "")
            print(f"[Chat] {username}: {contenido}")

            if es_mensaje_de_canje(username, contenido):
                print(f"🎯 ¡Canje detectado!")
                usuario = extraer_usuario(contenido)
                item = extraer_item(contenido)
                enviar_a_discord(usuario, item, contenido)

    except Exception as e:
        print(f"⚠️ Error procesando mensaje: {e}")


def on_error(ws, error):
    print(f"❌ Error WebSocket: {error}")


def on_close(ws, close_status_code, close_msg):
    print("🔌 Conexión cerrada. Reconectando en 5 segundos...")
    time.sleep(5)
    iniciar_bot()


def on_open(ws):
    print("🔗 WebSocket conectado a Kick...")


def ping_loop(ws):
    while True:
        time.sleep(25)
        try:
            ws.send(json.dumps({"event": "pusher:ping", "data": {}}))
        except:
            break


def iniciar_bot():
    ws = websocket.WebSocketApp(
        KICK_WS_URL,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    threading.Thread(target=ping_loop, args=(ws,), daemon=True).start()
    print(f"\n🚀 Bot iniciado — Monitoreando: {KICK_CHANNEL}")
    print(f"🔍 Detectando mensajes de: BotRix (cualquier capitalización)")
    print(f"🔑 Palabras clave: {', '.join(PALABRAS_CLAVE)}\n")
    ws.run_forever()


if __name__ == "__main__":
    iniciar_bot()