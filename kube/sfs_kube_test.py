from kubernetes import client, config, stream # type: ignore
import json

config.load_kube_config()

namespace = 'default'
pod_name = 'shared-file-system-pod'
container_name = 'minikube'

v1 = client.CoreV1Api()

shared_file_system_out_directory = "/data/"
output = shared_file_system_out_directory+"reducer"

reducer_data = {f'key{i}': f'value{i}' for i in range(50)}  # Adjust the range for larger data
reducer_data_str = json.dumps(reducer_data)

# Command to write data to the file in the mounted volume
command = [
    '/bin/sh',
    '-c',
    f'echo \'{reducer_data_str}\' > {output}'
]

response = stream.stream(
    v1.connect_get_namespaced_pod_exec,
    pod_name,
    namespace,
    command=command,
    container=container_name,
    stderr=True,
    stdin=False,
    stdout=True,
    tty=False
)

print("Response: ", response)

# Verify that the file has been created
command = [
    '/bin/sh',
    '-c',
    f'cat {output} | less'
]

response = stream.stream(
    v1.connect_get_namespaced_pod_exec,
    pod_name,
    namespace,
    command=command,
    container=container_name,
    stderr=True,
    stdin=False,
    stdout=True,
    tty=False
)

print("File contents: ", response)