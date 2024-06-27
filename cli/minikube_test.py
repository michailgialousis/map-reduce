# from kubernetes import client, config
#
# # Load kubeconfig
# config.load_kube_config()
#
# # Create an API client
# v1 = client.CoreV1Api()
#
# # Get the list of pods in the default namespace (or specify your namespace)
# namespace = 'default'
# pods = v1.list_namespaced_pod(namespace)
#
# # Print details about each pod
# for pod in pods.items:
#     print(f"Pod Name: {pod.metadata.name}")
#     print(f"Namespace: {pod.metadata.namespace}")
#     print(f"Node Name: {pod.spec.node_name}")
#     print(f"Pod IP: {pod.status.pod_ip}")
#     print(f"Host IP: {pod.status.host_ip}")
#     print(f"Status: {pod.status.phase}")
#     print(f"Start Time: {pod.status.start_time}")
#     print("\n")
from kubernetes import client, config
from kubernetes.stream import stream
import etcd3
import subprocess

# Load kubeconfig
config.load_kube_config()

# Create API clients
v1 = client.CoreV1Api()

# Get list of pods in the default namespace
namespace = 'default'
pods = v1.list_namespaced_pod(namespace)

# Function to execute a command in a pod
def exec_command_in_pod(pod_name, namespace, command):
    resp = stream(v1.connect_get_namespaced_pod_exec,
                  pod_name,
                  namespace,
                  command=command,
                  stderr=True, stdin=False,
                  stdout=True, tty=False)
    return resp


# Create an etcd client
client = etcd3.client(host="127.0.0.1", port=58317)


for pod in pods.items:
    pod_name = pod.metadata.name
    print(f"Pod Name: {pod_name}")
    print(f"Namespace: {pod.metadata.namespace}")
    print(f"Node Name: {pod.spec.node_name}")
    print(f"Pod IP: {pod.status.pod_ip}")
    print(f"Host IP: {pod.status.host_ip}")
    print(f"Status: {pod.status.phase}")
    print(f"Start Time: {pod.status.start_time}")

    # Execute a command inside the pod (e.g., print environment variables)
    command = ["/bin/sh", "-c", "env"]
    env_vars = exec_command_in_pod(pod_name, namespace, command)
    # print(f"Environment Variables: {env_vars}")

    # Get some values from etcd stored by this pod
    worker_id = "worker_1000"  # Assuming worker_id is the pod name
    job_id = "job1"  # Replace with actual job_id if known
    value, _ = client.get(f"{job_id}/{worker_id}/status/")
    print(f"Status of worker [{worker_id}], job [{job_id}] has value '{value.decode()}'")

    print("----")

