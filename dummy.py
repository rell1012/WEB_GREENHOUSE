import requests
import time
import random

URL = "http://127.0.0.1:5000/api/sensor-data"

print("🌱 Menyalakan ESP32 Virtual (Sensor Level Air 6.2cm)...")
print("Tekan Ctrl+C untuk mematikan.")

kel_tanah = 70.0
ultrasonik = 3.0  # 3 cm (Air penuh)

while True:
    try:
        kel_tanah -= random.uniform(0.1, 0.5)
        ultrasonik += random.uniform(0.05, 0.2)
        
        # LOGIKA LEVEL AIR (Sesuai Hardware Asli)
        if ultrasonik <= 3.0:
            # Air full merendam sensor
            tetes_air_raw = random.randint(1000, 1200) 
        elif ultrasonik <= 6.2:
            # Air turun, sisa kena ujung bawah sensor (300 - 900)
            tetes_air_raw = int(300 + ((6.2 - ultrasonik) / 3.2) * 600) + random.randint(-30, 30)
        else:
            # Air di bawah 6.2cm (Sensor ngatung di udara, ADC 0 - 30)
            tetes_air_raw = random.randint(0, 30)

        # Event Simulasi 
        if kel_tanah < 35.0:
            print("\n🌧️ >>> SIMULASI: Petani menyiram media tanam! <<<")
            kel_tanah = random.uniform(75.0, 85.0)
            
        if ultrasonik > 24.0:
            print("\n🚰 >>> SIMULASI: Petani mengisi penuh air tembikar! <<<")
            ultrasonik = random.uniform(2.5, 4.0)

        kel_tanah = max(0.0, min(100.0, kel_tanah))
        ultrasonik = max(2.0, min(26.0, ultrasonik))
        
        data = {
            "api_key": "ESP32_GREENHOUSE_SECURE_2026",
            "kel_tanah": round(kel_tanah, 1),
            "ultrasonik": round(ultrasonik, 1),
            "tetes_air": max(0, tetes_air_raw)
        }

        response = requests.post(URL, json=data)

        if response.status_code == 200:
            status_sensor = "KERENDAM" if data['tetes_air'] > 300 else "NGATUNG/AMAN"
            print(f"✅ Data Masuk | Tanah: {data['kel_tanah']:04.1f}% | Ultra: {data['ultrasonik']:04.1f}cm | Sensor Atas: {status_sensor} ({data['tetes_air']})")
        else:
            print(f"⚠️ Ditolak server. Kode: {response.status_code}")

    except requests.exceptions.RequestException:
        print("❌ Gagal mengirim. Pastikan app.py sedang berjalan!")

    time.sleep(5)