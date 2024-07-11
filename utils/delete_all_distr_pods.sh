#!/usr/bin/bash

kubectl delete --force=true --grace-period=0 pod temp-pod

kubectl get pods -n default -o name | rg "distr-" | sed -e "s/^pod\///" | while read line; do kubectl delete --force=true --grace-period=0 pod $line; done
etcdctl del "" --from-key=true

kubectl apply -f temp_pod.yml

while [[ $(kubectl get pods temp-pod -o 'jsonpath={..status.phase}') != "Running" ]]; do echo "Waiting for pod to be running" && sleep 1; done

kubectl exec temp-pod -- rm -rf /mnt/pvc/distr_*

kubectl delete --force=true --grace-period=0 pod temp-pod