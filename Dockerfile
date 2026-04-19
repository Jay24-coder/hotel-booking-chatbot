FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY main_chainlit.py app/ .

CMD ["chainlit", "run", "main_chainlit.py", "-w"]