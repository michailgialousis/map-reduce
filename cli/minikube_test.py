from kubernetes import client, config
import etcd3

# Load kubeconfig
config.load_kube_config()

# Create an etcd client
etcd = etcd3.client(host="127.0.0.1", port=58317)
etcd.put('foo', 'bar')
value, _ = etcd.get('foo')
print(f"etcd key 'foo' has value '{value.decode()}'")
