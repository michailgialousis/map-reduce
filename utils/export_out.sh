#!/bin/bash

JOB_ID=$1

if [ -z "$JOB_ID" ]; then
  echo "No argument provided."
  exit 1
fi

kubectl delete --force=true --grace-period=0 pod temp-pod
kubectl apply -f temp_pod.yml

while [[ $(kubectl get pods temp-pod -o 'jsonpath={..status.phase}') != "Running" ]]; do echo "Waiting for pod to be running" && sleep 1; done

kubectl cp temp-pod:/mnt/pvc/out/$JOB_ID .

kubectl delete --force=true --grace-period=0 pod temp-pod