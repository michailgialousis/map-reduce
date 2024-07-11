FROM python:3.12-slim

# WORKDIR /auth_service

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY my_auth.py .

COPY /instance/test.db /mnt/data/auth/test.db

RUN mkdir -p /mnt/data/auth && chmod -R 777 /mnt/data/auth

EXPOSE 19929

ENTRYPOINT [ "python",  "my_auth.py" ] 