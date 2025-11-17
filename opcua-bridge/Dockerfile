FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir opcua paho-mqtt

COPY bridge.py .

CMD ["python", "-u", "bridge.py"]
