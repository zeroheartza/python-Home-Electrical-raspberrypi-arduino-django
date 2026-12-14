# Home Electrical Monitor (IoT)

![ESP8266](https://img.shields.io/badge/ESP8266-Arduino-00979D?logo=arduino&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto-660066?logo=eclipsemosquitto&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-A22846?logo=raspberrypi&logoColor=white)
![InfluxDB](https://img.shields.io/badge/InfluxDB-22ADF6?logo=influxdb&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-F46800?logo=grafana&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?logo=django&logoColor=white)
![Docker](https://img.shields.io/badge/Docker%20Compose-2496ED?logo=docker&logoColor=white)

ระบบวัดการใช้ไฟฟ้าในบ้าน: เซนเซอร์อ่านค่ากำลังไฟ ส่งผ่าน MQTT ไปเก็บใน InfluxDB บน Raspberry Pi
แล้วแสดงผลแบบเรียลไทม์ด้วย **Grafana** (กำลังไฟ, หน่วยที่ใช้, ค่าไฟโดยประมาณ) และมีเว็บ Django สำหรับคำนวณหน่วยไฟตามช่วงเวลาที่เลือก

## สถาปัตยกรรม

```
┌──────────────────────┐  MQTT   ┌───────────┐       ┌──────────────────┐        ┌───────────┐
│ ESP8266 + PZEM-004T  │───────▶ │ Mosquitto │ ────▶ │ bridge (Python)  │ ─────▶ │ InfluxDB  │
│ อ่านกำลังไฟ (W) ทุก 60 วิ│ home/   └───────────┘  sub  │ mqtt_to_influx.py│ write  └─────┬─────┘
└──────────────────────┘ power/node1                  └──────────────────┘              │ query
                                                                         ┌──────────────┴─────────────┐
                                                                         ▼                            ▼
                                                                  ┌─────────────┐             ┌──────────────┐
                                                                  │  Grafana    │             │ Django web   │
                                                                  │  dashboard  │             │ คำนวณ kWh ตาม │
                                                                  └─────────────┘             │ ช่วงเวลา       │
                                                                                              └──────────────┘
```

| ส่วน | โฟลเดอร์ | ทำอะไร |
|---|---|---|
| **อุปกรณ์วัด** | `mqtt_to_sever/` | โค้ด Arduino บน ESP8266 อ่านค่าจาก PZEM-004T v3.0 แล้ว publish ค่ากำลังไฟ (วัตต์) ไปที่ topic `home/power/<device>` ทุก 1 นาที |
| **Bridge** | `bridge/` | สคริปต์ Python (paho-mqtt) subscribe `home/power/#` แล้วเขียนลง InfluxDB เป็น measurement `power` ใช้ชื่อ device เป็น tag จึงรองรับมิเตอร์หลายตัว ข้อมูลที่ไม่ใช่ตัวเลขหรือติดลบจะถูกข้าม มี unit test |
| **Grafana** | `grafana/` | provision datasource และ dashboard ให้อัตโนมัติ เปิดมาก็เห็นกราฟทันที |
| **เว็บรายงาน** | `project/` | Django ดึงข้อมูลจาก InfluxDB ตามวันเวลาที่เลือก แล้วรวมเป็นหน่วยไฟ (kWh) |
| **Deploy** | `docker-compose.yml` | รัน Mosquitto + InfluxDB + bridge + Grafana บน Pi ด้วยคำสั่งเดียว |

## Grafana dashboard

Dashboard **Home Power Monitor** (`grafana/dashboards/home-power.json`) ประกอบด้วย:

| Panel | Query (InfluxQL) |
|---|---|
| กำลังไฟตอนนี้ (W) | `last("value")` |
| หน่วยไฟที่ใช้ในช่วงที่เลือก (kWh) | `integral("value", 1h) / 1000` |
| ค่าไฟโดยประมาณ (บาท) | `integral("value", 1h) / 1000 * $rate` |
| กำลังไฟสูงสุด | `max("value")` |
| กราฟกำลังไฟตามเวลา แยกรายอุปกรณ์ | `mean("value") GROUP BY time($__interval), "device"` |
| หน่วยไฟรายวัน (กราฟแท่ง) | `integral(...) GROUP BY time(1d) tz('Asia/Bangkok')` |

เลือกอุปกรณ์ได้ด้วยตัวแปร `$device` และแก้ค่าไฟต่อหน่วยได้ที่ตัวแปร `$rate` (ค่าเริ่มต้น 4.5 บาท/kWh)

## วิธีคำนวณหน่วยไฟ

พลังงาน (kWh) คือพื้นที่ใต้กราฟกำลังไฟ (W) ตามเวลา หารด้วย 1000
- Grafana ใช้ `integral("value", 1h) / 1000` ของ InfluxDB
- Django ใช้ข้อเท็จจริงว่าได้ค่ามานาทีละครั้ง: แต่ละจุดคือ `W × 1/60 ชั่วโมง`

```python
for p in points:
    kwh += float(p["value"]) / (1000 * 60)
```

## วิธีรัน

### 1. ESP8266
1. ติดตั้งไลบรารีใน Arduino IDE: `ESP8266WiFi`, `PubSubClient`, `PZEM004Tv30`
2. คัดลอก `mqtt_to_sever/secrets.example.h` เป็น `secrets.h` แล้วใส่ Wi-Fi และ IP ของ Pi (`secrets.h` อยู่ใน `.gitignore`)
3. ต่อ PZEM-004T ที่ขา RX/TX = GPIO5/GPIO4 แล้วอัปโหลด

### 2. Raspberry Pi (Docker Compose)
```bash
cp .env.example .env          # ตั้ง GRAFANA_ADMIN_PASSWORD
docker compose up -d
```
- Grafana: `http://<pi-ip>:3000` (user `admin`) เปิดมาเจอ dashboard เลย
- MQTT broker: `<pi-ip>:1883`
- InfluxDB: `<pi-ip>:8086` database `home_power`

ถ้าไม่ใช้ Docker ก็รัน bridge ตรงๆ ได้:
```bash
pip install -r requirements.txt
MQTT_HOST=localhost INFLUX_HOST=localhost python bridge/mqtt_to_influx.py
```

ทดสอบโดยไม่ต้องมีบอร์ด (ส่งค่าปลอมเข้า broker):
```bash
mosquitto_pub -h <pi-ip> -t home/power/node1 -m 350.5
```

### 3. เว็บ Django
```bash
cd project
pip install -r ../requirements.txt
export DJANGO_SECRET_KEY=your-secret INFLUX_HOST=<pi-ip>
python manage.py runserver
```
เปิด `http://localhost:8000` เลือกวันเวลาเริ่มต้นและสิ้นสุด แล้วกดค้นหา

### Unit test ของ bridge
```bash
cd bridge && python -m unittest -v
```

## ที่มา

โปรเจกต์ IoT ส่วนตัว ต่อฮาร์ดแวร์จริงตั้งแต่เซนเซอร์ ไมโครคอนโทรลเลอร์ message broker ฐานข้อมูล time-series ไปจนถึง dashboard
