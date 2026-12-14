# Home Electrical Monitor (IoT)

![ESP8266](https://img.shields.io/badge/ESP8266-Arduino-00979D?logo=arduino&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto-660066?logo=eclipsemosquitto&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-A22846?logo=raspberrypi&logoColor=white)
![InfluxDB](https://img.shields.io/badge/InfluxDB-22ADF6?logo=influxdb&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?logo=django&logoColor=white)

ระบบวัดการใช้ไฟฟ้าในบ้าน: เซนเซอร์อ่านค่ากำลังไฟ ส่งผ่าน MQTT ไปเก็บบน Raspberry Pi
แล้วดูผลผ่านเว็บ Django ว่าช่วงเวลาที่เลือกใช้ไฟไปกี่หน่วย (kWh)

## สถาปัตยกรรม

```
┌───────────────────────┐   MQTT (1883)   ┌──────────────────────────┐        ┌──────────────┐
│ ESP8266 + PZEM-004T   │ ──────────────▶ │ Raspberry Pi             │ query  │ Django web   │
│ อ่านกำลังไฟ (W) ทุก 60 วิ │   publish topic │ Mosquitto ➜ InfluxDB      │ ◀───── │ เลือกช่วงเวลา  │
└───────────────────────┘                 └──────────────────────────┘        │ คำนวณ kWh     │
                                                                              └──────────────┘
```

| ส่วน | โฟลเดอร์ | ทำอะไร |
|---|---|---|
| **อุปกรณ์วัด** | `mqtt_to_sever/` | โค้ด Arduino สำหรับ ESP8266 อ่านค่าจาก PZEM-004T v3.0 แล้ว publish ค่ากำลังไฟ (วัตต์) ขึ้น MQTT broker ทุก 1 นาที reconnect อัตโนมัติถ้าหลุด |
| **เว็บรายงาน** | `project/` | Django ดึงข้อมูลจาก InfluxDB ตามวันเวลาที่ผู้ใช้เลือก แล้วรวมเป็นพลังงานที่ใช้ (kWh) |

ส่วนที่ส่งข้อมูลจาก MQTT เข้า InfluxDB บน Pi (เช่น Telegraf หรือ Node-RED) ตั้งค่าบนเครื่อง ไม่ได้อยู่ใน repo นี้

## วิธีคำนวณ

ESP8266 ส่งค่ากำลังไฟ (W) นาทีละครั้ง พลังงานแต่ละนาทีจึงเท่ากับ `W × (1/60) ชั่วโมง`
รวมทุกจุดในช่วงเวลาแล้วหาร 1000 ได้หน่วยเป็น kWh:

```python
for p in points:
    kwh += float(p["value"]) / (1000 * 60)
```

## วิธีรัน

### 1. ESP8266
1. ติดตั้งไลบรารีใน Arduino IDE: `ESP8266WiFi`, `PubSubClient`, `PZEM004Tv30`
2. คัดลอก `mqtt_to_sever/secrets.example.h` เป็น `secrets.h` แล้วใส่ Wi-Fi และ MQTT ของคุณ (`secrets.h` อยู่ใน `.gitignore`)
3. ต่อ PZEM-004T ที่ขา RX/TX = GPIO5/GPIO4 แล้วอัปโหลด

### 2. Raspberry Pi
ติดตั้ง Mosquitto และ InfluxDB (1.x) แล้วตั้งให้ข้อมูลจาก topic ไปเก็บใน database `mysampledb`

### 3. เว็บ Django
```bash
cd project
pip install -r ../requirements.txt
export DJANGO_SECRET_KEY=your-secret      # ดู .env.example
python manage.py runserver
```
เปิด `http://localhost:8000` เลือกวันเวลาเริ่มต้นและสิ้นสุด แล้วกดค้นหา

## ที่มา

โปรเจกต์ IoT ส่วนตัว ต่อฮาร์ดแวร์จริงตั้งแต่เซนเซอร์ ไมโครคอนโทรลเลอร์ message broker ไปจนถึงเว็บแสดงผล
