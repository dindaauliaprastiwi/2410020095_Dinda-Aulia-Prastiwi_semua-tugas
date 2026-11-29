import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER = "localhost"  # Mosquitto lokal
MQTT_PORT = 1883
MQTT_CLIENT_ID = "PythonDevice-001"
TOPIC_SUHU = "iot/kelas/sensor/suhu"
TOPIC_LED = "iot/kelas/aktuator/led"
TOPIC_STATUS = "iot/kelas/status/led"  # feedback status LED
INTERVAL_PUBLISH = 5  # detik

# ================= STATE GLOBAL =================
led_state = "OFF"  # status LED saat ini

# ================= CALLBACK MQTT =================
def on_connect(client, _userdata, _flags, reason_code, _properties):
    del _userdata, _flags, _properties
    if not getattr(reason_code, "is_failure", reason_code != 0):
        print("[MQTT] Terhubung ke broker")
        client.subscribe(TOPIC_LED, qos=0)
        print(f"[MQTT] Subscribe ke topik: {TOPIC_LED}")
    else:
        print(f"[MQTT] Gagal terhubung, kode: {reason_code}")


def on_message(client, _userdata, msg):
    """Dipanggil setiap ada pesan pada topik yang di-subscribe."""
    global led_state
    del _userdata

    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_LED:
        if payload in ("ON", "1"):
            led_state = "ON"
            print("[AKTUATOR] LED MENYALA")
        elif payload in ("OFF", "0"):
            led_state = "OFF"
            print("[AKTUATOR] LED MATI")
        else:
            print(f"[AKTUATOR] Perintah tidak dikenal: {payload}")
            return

    # Kirim feedback status kembali ke broker
    client.publish(TOPIC_STATUS, led_state, qos=0)
    print(f"[MQTT] Publish status: {TOPIC_STATUS} -> {led_state}")


def on_disconnect(_client, _userdata, _disconnect_flags, reason_code, _properties):
    del _client, _userdata, _disconnect_flags, _properties
    print(f"[MQTT] Terputus (kode: {reason_code}). Mencoba reconnect...")


# ================= PEMBACAAN SENSOR =================
def baca_suhu():
    """
    Simulasi pembacaan suhu DHT22.
    Jika menggunakan DHT22 asli di Raspberry Pi, ganti dengan:
    import Adafruit_DHT
    sensor = Adafruit_DHT.DHT22
    pin = 4
    hum, temp = Adafruit_DHT.read_retry(sensor, pin)
    return round(temp, 2) if temp is not None else None
    """
    # Simulasi: suhu acak antara 24.0 - 30.0°C dengan fluktuasi halus
    base = 27.0
    noise = random.uniform(-1.5, 1.5)
    return round(base + noise, 2)


# ================= THREAD PUBLISH SENSOR =================
def publish_loop(client):
    """Loop terpisah untuk publish data sensor setiap INTERVAL_PUBLISH detik."""
    while True:
        suhu = baca_suhu()

        if suhu is not None:
            client.publish(TOPIC_SUHU, str(suhu), qos=0)
            print(f"[SENSOR] Publish suhu: {TOPIC_SUHU} -> {suhu} deg C")

        time.sleep(INTERVAL_PUBLISH)


# ================= MAIN =================
def main():
    # Buat client MQTT menggunakan API callback Paho MQTT versi 2.
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311
    )

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    # Koneksi ke broker lokal
    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

    # Jalankan loop network di background
    client.loop_start()

    # Tunggu sebentar agar koneksi selesai
    time.sleep(1)

    # Jalankan thread publish sensor
    publisher = threading.Thread(
        target=publish_loop,
        args=(client,),
        daemon=True
    )
    publisher.start()

    try:
        # Loop utama: tunggu interrupt
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
