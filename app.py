from flask import Flask, render_template, redirect, request, jsonify, url_for
from blockchain import Blockchain
from sensor_simulator import get_sensor_data
from datetime import datetime
import json

# --- EKLENEN KÜTÜPHANELER ---
import threading
import time
import requests

app = Flask(__name__)
blockchain = Blockchain()

# Basit API anahtarı
API_KEY = "gizli_anahtar"


def datetimeformat(value):
    return datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")


app.jinja_env.filters["datetimeformat"] = datetimeformat


def evaluate_status(data: dict) -> dict:
    """
    Sensör verisini eşiklere göre NORMAL / ALARM olarak etiketler.
    """
    alarms = []

    temp = data.get("temperature")
    water = data.get("water_level")
    smoke = data.get("smoke_level")
    door = data.get("door")

    # Sıcaklık: çok yüksekse alarm
    if temp is not None and temp > 80:
        alarms.append("Yüksek sıcaklık (yangın riski)")

    # Su seviyesi: çok düşükse alarm
    if water is not None and water < 15:
        alarms.append("Su seviyesi kritik derecede düşük")

    # Duman: çok yüksekse alarm
    if smoke is not None and smoke > 85:
        alarms.append("Yüksek duman yoğunluğu (yangın ihtimali)")

    # Kapı: tek başına değil, risk varken açık ise alarm sebebi
    if door == "Açık" and (
        (temp is not None and temp > 70)
        or (smoke is not None and smoke > 60)
    ):
        alarms.append("Riskli durumda araç çıkış kapısı açık")

    if alarms:
        data["status"] = "ALARM"
        data["alarm_reasons"] = alarms
    else:
        data["status"] = "NORMAL"

    return data


def validate_sensor_payload(data: dict):
    """
    /api/sensor için gelen JSON gövdesini kontrol eder.
    """
    required_fields = ["temperature", "water_level", "smoke_level", "door"]

    for field in required_fields:
        if field not in data:
            return False, f"Eksik alan: {field}"

    try:
        float(data["temperature"])
        int(data["water_level"])
        int(data["smoke_level"])
        str(data["door"])
    except (ValueError, TypeError):
        return False, "Veri tipleri hatalı"

    if int(data["water_level"]) < 0 or int(data["water_level"]) > 100:
        return False, "Su seviyesi 0-100 aralığında olmalı"

    if int(data["smoke_level"]) < 0 or int(data["smoke_level"]) > 100:
        return False, "Duman 0-100 aralığında olmalı"

    if data["door"] not in ["Açık", "Kapalı"]:
        return False, "Kapı değeri 'Açık' veya 'Kapalı' olmalı"

    return True, None


@app.route("/")
def index():
    valid = blockchain.is_chain_valid()
    chain = blockchain.chain
    chain_length = len(chain)
    latest_block = blockchain.get_latest_block()

    # SON BLOK ALARM MI? (ses için)
    latest_is_alarm = (
        isinstance(latest_block.data, dict)
        and latest_block.data.get("status") == "ALARM"
    )

    has_alarm = any(
        isinstance(b.data, dict) and b.data.get("status") == "ALARM"
        for b in chain
    )

    total_alarm = sum(
        1 for b in chain
        if isinstance(b.data, dict) and b.data.get("status") == "ALARM"
    )

    total_normal = sum(
        1 for b in chain
        if isinstance(b.data, dict) and b.data.get("status") == "NORMAL"
    )

    # SADECE ALARM TABLOSU İÇİN SON 10 ALARM
    sensor_blocks = [
        b for b in chain
        if isinstance(b.data, dict) and "temperature" in b.data
    ]
    alarm_blocks = [
        b for b in sensor_blocks
        if b.data.get("status") == "ALARM"
    ]
    last_alarm_blocks = alarm_blocks[-10:]

    return render_template(
        "index.html",
        chain=chain,
        valid=valid,
        chain_length=chain_length,
        latest_block=latest_block,
        has_alarm=has_alarm,
        latest_is_alarm=latest_is_alarm,  # ses için
        total_alarm=total_alarm,
        total_normal=total_normal,
        difficulty=blockchain.difficulty,
        alarm_blocks=last_alarm_blocks,
    )




@app.route("/add", methods=["POST"])
def add_block():
    data = get_sensor_data()
    data["source"] = "Simülatör"
    data = evaluate_status(data)
    blockchain.add_block(data)
    return redirect(url_for("index"))


@app.route("/tamper", methods=["POST"])
def tamper_block():
    index = int(request.form["index"])

    if index <= 0 or index >= len(blockchain.chain):
        return redirect(url_for("index"))

    block = blockchain.chain[index]

    if isinstance(block.data, dict):
        block.data["tampered"] = True
        block.data["status"] = "ALARM"
        block.data["alarm_reasons"] = block.data.get("alarm_reasons", []) + [
            "Veri manipülasyonu"
        ]
        block.data["source"] = block.data.get("source", "Bilinmeyen")

    return redirect(url_for("index"))


@app.route("/reset", methods=["POST"])
def reset_chain():
    global blockchain
    blockchain = Blockchain()
    return redirect(url_for("index"))


@app.route("/api/sensor", methods=["POST"])
def api_sensor():
    api_key = request.headers.get("X-API-KEY")
    if api_key != API_KEY:
        return jsonify({"status": "error", "message": "Yetkisiz istek"}), 401

    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "JSON veri yok"}), 400

    ok, error = validate_sensor_payload(data)
    if not ok:
        return jsonify({"status": "error", "message": error}), 400

    data["source"] = "IoT"
    data = evaluate_status(data)
    blockchain.add_block(data)

    return jsonify({"status": "ok"}), 200


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"status": "ok"}), 200


# --- OTOMATİK IoT BOTU (her 60 sn'de bir veri gönderiyor) ---
def auto_iot_client():
    url = "http://127.0.0.1:5000/api/sensor"
    headers = {
        "Content-Type": "application/json",
        "X-API-KEY": API_KEY,
    }

    while True:
        try:
            # IoT cihazı gibi rastgele sensör verisi üret
            data = get_sensor_data()

            # İsteği Flask API'ye gönder
            response = requests.post(url, json=data, headers=headers, timeout=5)
            print("[AUTO-IOT]", response.status_code, response.text)

        except Exception as e:
            # Hata olursa sadece logla, döngü devam etsin
            print("[AUTO-IOT] Hata:", e)

        # 60 saniye bekle (istersen 30 yapabilirsin)
        time.sleep(60)


if __name__ == "__main__":
    # Arka planda IoT botunu başlat
    thread = threading.Thread(target=auto_iot_client, daemon=True)
    thread.start()

    # Flask sunucusunu başlat
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
