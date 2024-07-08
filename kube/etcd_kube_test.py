import etcd3

# Replace 'your_minikube_ip' and 'your_node_port' with your actual Minikube IP and NodePort
minikube_ip = "192.168.49.2"
node_port = 2379  # The NodePort that your etcd service is exposed on

# Create an etcd client instance
etcd = etcd3.client(host='localhost', port=node_port)

# kubectl port-forward pod/etcd-0 2379:2379
# kubectl exec shared-file-system-pod -- ls data
# Put a key-value pair into etcd
# etcd.put('foo', 'bar')

# Get the value of the key 'foo'
value, metadata = etcd.get('foo')
print(value)
print(f'The value of "foo" is: {value.decode()}')

# List all keys
print("Listing all keys:")
for value, metadata in etcd.get_all():
    print(value.decode())

# Delete a key

# kubectl port-forward pod/flask-auth-0 32139:19929