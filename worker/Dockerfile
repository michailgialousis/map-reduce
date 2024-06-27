FROM python:3.12.3-alpine3.20

RUN mkdir /app

RUN apk update
RUN apk add git

ADD ./requirements.txt  /app/requirements.txt
ADD ./worker.py /app/worker.py

RUN pip install -r /app/requirements.txt

EXPOSE 19921

CMD [ "python", "./app/worker.py" ]
