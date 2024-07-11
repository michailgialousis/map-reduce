FROM python:3.12.3-alpine3.20

RUN mkdir /app

RUN apk update
RUN apk add git curl neovim

ADD ./requirements.txt  /app/requirements.txt
ADD ./master.py /app/master.py

RUN pip install -r /app/requirements.txt

ENTRYPOINT ["python", "./app/master.py"]
