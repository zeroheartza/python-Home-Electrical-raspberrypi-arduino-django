FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "paho-mqtt>=2.0" "influxdb>=5.3"
COPY mqtt_to_influx.py .
CMD ["python", "-u", "mqtt_to_influx.py"]
