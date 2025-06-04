FROM python:3.8-slim

RUN apt-get update && apt-get install -y build-essential

WORKDIR /app
COPY . /app

RUN pip install --upgrade pip \
    && pip install -r database/operate/requirements.txt
