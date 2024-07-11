import etcd3
import time

# Replace 'your_minikube_ip' and 'your_node_port' with your actual Minikube IP and NodePort
minikube_ip = "etcd.default.svc.cluster.local"
node_port = 2379  # The NodePort that your etcd service is exposed on

# Create an etcd client instance
etcd = etcd3.client(host="localhost", port=node_port)
t = time.time()

print(f"Current Time: {t}")
# Put a key-value pair into etcd
etcd.put("time", f"{t}")

# Get the value of the key 'foo'
value, metadata = etcd.get("time")
print(f'The value of "time" is: {value.decode()}')  # type:ignore

# List all keys
print("Listing all keys:")
for value, metadata in etcd.get_all():
    print(value.decode())
