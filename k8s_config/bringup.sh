#!/usr/bin/bash

# etcd service and pv
kubectl apply -f ./etcd/etcd_pv.yml
kubectl apply -f ./etcd/etcd_service.yml

# shared file system (sfs) pv and storage class
kubectl apply -f ./sfs/sfs_pv.yml
kubectl apply -f ./sfs/sfs_class.yml

kubectl cp ./sfs/TFOTR.txt default/shared-file-system-pod:/data/TFOTR.txt

# auth service
# TODO

