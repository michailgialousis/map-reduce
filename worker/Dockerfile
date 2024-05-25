FROM python:3.12.3-alpine3.20

RUN mkdir /app
ADD ./worker.py /app/worker.py

EXPOSE 19921

CMD [ "python", "./app/worker.py" ]
