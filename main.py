from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import paho.mqtt.publish as publish
import paho.mqtt.client as mqtt
import threading

# -------------------------
# CONFIGURACIÓN MQTT
# -------------------------
MQTT_BROKER = "broker.emqx.io"
MQTT_CMD_TOPIC = "esp32/esp32_01/cmd"
MQTT_STATE_TOPIC = "esp32/esp32_01/state"

# -------------------------
# FASTAPI
# -------------------------
app = FastAPI(
    title="ESP32 MQTT API",
    description="Servidor intermedio Web ↔ MQTT ↔ ESP32",
    version="1.0"
)

# 🔓 CORS (para páginas web externas)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # permite cualquier dominio
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# ESTADOS DE PINES
# -------------------------
# pin (str) -> "ON" / "OFF"
pin_state = {}

# -------------------------
# MQTT CALLBACK
# -------------------------
def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        # Espera: PIN:2:ON
        parts = payload.split(":")
        if len(parts) == 3 and parts[0] == "PIN":
            pin = parts[1]
            state = parts[2]
            pin_state[pin] = state
            print(f"[MQTT] Pin {pin} -> {state}")
    except Exception as e:
        print("Error MQTT:", e)

# -------------------------
# MQTT LOOP (HILO)
# -------------------------
def mqtt_loop():
    client = mqtt.Client()
    client.on_message = on_message
    client.connect(MQTT_BROKER, 1883, 60)
    client.subscribe(MQTT_STATE_TOPIC)
    client.loop_forever()

threading.Thread(target=mqtt_loop, daemon=True).start()

# -------------------------
# ENDPOINTS HTTP
# -------------------------
@app.get("/")
def root():
    return {"status": "API MQTT ESP32 ACTIVA"}

@app.get("/pin/{pin}/on")
def pin_on(pin: int):
    publish.single(
        MQTT_CMD_TOPIC,
        f"PIN:{pin}:ON",
        hostname=MQTT_BROKER
    )
    return {"pin": pin, "state": "ON"}

@app.get("/pin/{pin}/off")
def pin_off(pin: int):
    publish.single(
        MQTT_CMD_TOPIC,
        f"PIN:{pin}:OFF",
        hostname=MQTT_BROKER
    )
    return {"pin": pin, "state": "OFF"}

@app.get("/pin/{pin}/state")
def pin_status(pin: int):
    return {
        "pin": pin,
        "state": pin_state.get(str(pin), "UNKNOWN")
    }

@app.get("/pins")
def all_pins():
    return pin_state
