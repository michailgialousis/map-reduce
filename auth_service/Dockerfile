FROM python:3.12-slim

WORKDIR /auth_service

COPY requirements.txt .

RUN pip install  -r requirements.txt

COPY my_auth.py .

EXPOSE 19929

ENTRYPOINT [ "sleep",  "7200" ] 