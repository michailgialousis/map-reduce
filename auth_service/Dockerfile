FROM python:3.12-slim

WORKDIR /auth_service

COPY requirements.txt .

RUN pip install  -r requirements.txt

COPY my_auth.py .

ENV FLASK_APP=my_auth.py

EXPOSE 19929

CMD ["python", "-m","flask", "run", "--host=0.0.0.0","--port=19929"]