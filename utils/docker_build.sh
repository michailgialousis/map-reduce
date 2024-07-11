#!/usr/bin/bash

docker build -t c4n0pus/distr-master ./master
docker build -t c4n0pus/distr-worker ./worker

docker push c4n0pus/distr-master
docker push c4n0pus/distr-worker
