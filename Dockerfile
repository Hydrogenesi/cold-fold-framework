FROM python:3.11-slim

WORKDIR /engine

COPY ./engine /engine
COPY ./cycles /engine/cycles
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

CMD ["python", "main.py"]
