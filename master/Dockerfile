# Use Python base image with Alpine Linux
FROM python:3.12.3-alpine3.20

RUN apk add --no-cache gcc musl-dev libffi-dev git

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 19921

CMD ["python", "master_node.py"]