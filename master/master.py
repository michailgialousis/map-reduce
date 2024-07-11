import uuid
import sys
import os
import argparse
import subprocess
import shutil
import time
import xmlrpc.client
import etcd3
import math
import dill
import shlex
import base64
import xmlrpc.client
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from kubernetes import client, config
from kubernetes.client import (
    V1Pod,
    V1ObjectMeta,
    V1PodSpec,
    V1Container,
    V1VolumeMount,
    V1Volume,
    V1PersistentVolumeClaimVolumeSource,
)


class Job:
    IMAGE = "distr_worker"

    class Worker:
        def __init__(self):
            self.port = -1
            self.ip = 0
            self.status = ""
            self.type: str = ""
            self.id: str = ""
            self.job_id: str = ""
            self.input = None
            self.container = None
            self.output = None

    def __init__(self, s, m, r, id):
        self.id = id
        self.status = "Running"
        self.R = r
        self.M = m
        self.obj = dill.loads(base64.b64decode(s))
        self.s = s
        self.m_funcs = []
        self.r_funcs = []
        self.etcd_client = etcd3.client(os.environ["etcd_ip"], 2379)
        self.mappers: list[self.Worker] = []  # type: ignore
        self.reducers = {}

    def write_workers(self, w_list: list, type: str):
        # write [type] length
        # /job_id/type/len
        key = f"{self.id}/{type}/len"
        # print(key)
        # self.etcd_client.put(key, str(len(w_list)))
        for i, w in enumerate(w_list):
            # /job_id/type/type_i/uuid
            self.etcd_client.put(f"{self.id}/{type}/{type}_{i}", w.id)

    @staticmethod
    def hash(key: str | int):
        if key.isinstance() == "int":  # type: ignore
            key = str(key)
        return sum([int(x) for x in key])  # type: ignore

    @staticmethod
    def find_free_port():
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
            s.bind(("", 0))
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            return s.getsockname()[1]

    @staticmethod
    def get_pod_ip(pod_name, namespace="default"):
        # Load the kubeconfig file
        config.load_incluster_config()

        # Create an instance of the API class
        v1 = client.CoreV1Api()

        # Get the Pod details
        try:
            pod = v1.read_namespaced_pod(pod_name, namespace)
            return pod.status.pod_ip  # type: ignore
        except client.exceptions.ApiException as e:  # type: ignore
            if e.status == 404:
                print(f"Pod '{pod_name}' not found in namespace '{namespace}'")
            else:
                print(f"An error occurred: {e}")

        return None

    @staticmethod
    def get_pod_config(uuid, type):
        return V1Pod(
            api_version="v1",
            kind="Pod",
            metadata=V1ObjectMeta(name=f"distr-{type}-{uuid}"),
            spec=V1PodSpec(
                containers=[
                    V1Container(
                        name=f"distr-{type}-{uuid}",
                        # command=shlex.split("sleep 3600"),
                        env=[
                            client.V1EnvVar(name="etcd_ip", value=os.environ["etcd_ip"])
                        ],
                        image="c4n0pus/distr-worker",
                        volume_mounts=[
                            V1VolumeMount(name="sfs-storage", mount_path="/tmp")
                        ],
                    ),
                ],
                volumes=[
                    V1Volume(
                        name="sfs-storage",
                        persistent_volume_claim=V1PersistentVolumeClaimVolumeSource(
                            claim_name="sfs-pvc"
                        ),
                    )
                ],
            ),
        )

    def split_file(self):
        fsize = os.path.getsize(self.obj.input)
        chunk_size = fsize // self.M
        remainder = fsize % self.M

        self.create_mappers()

        with open(self.obj.input, "rb") as f:
            # create directory for split files:
            job_path = os.path.join(os.path.dirname(self.obj.input), f"distr_{self.id}")
            os.makedirs(job_path)

            self.jobpath = job_path

            for i, mapper in enumerate(self.mappers):
                bytes_read = f.read(
                    chunk_size + remainder if (i == chunk_size - 1) else chunk_size
                )
                filename = f"{os.path.basename(self.obj.input)}_{mapper.id}"
                split = os.path.join(job_path, filename)
                mapper.input = split
                with open(split, "wb") as g:
                    g.write(bytes_read)

    def instantiate_mapper(self):
        config.load_incluster_config()

        for i, w in enumerate(self.mappers):
            api_instance = client.CoreV1Api()
            namespace = "default"
            pod_config = self.get_pod_config(w.id, "mapper")
            pod_name = f"distr-mapper-{w.id}"
            try:
                _ = api_instance.create_namespaced_pod(namespace, pod_config)
            except client.exceptions.ApiException as e:  # type: ignore
                print("Exception when creating pod: %s\n" % e)

            # wait until pod is online

            while (
                api_instance.read_namespaced_pod(
                    name=pod_name, namespace=namespace
                ).status.phase  # type: ignore
                != "Running"
            ):
                time.sleep(0.5)

            # port = self.find_free_port()

            w.ip = self.get_pod_ip(pod_name)
            # container = docker_client.containers.run(
            #     self.IMAGE,
            #     detach=True,
            #     auto_remove=True,
            #     ports={"19921/tcp": port},
            #     volumes={w.input: {"bind": w.input, "mode": "ro"}},
            # )

            # w.port = port
            # w.container = container

            # provision worker
            args = {
                "worker_id": w.id,
                "job_id": self.id,
                "worker_type": "map",
                "job_obj": self.s,
                "fin": w.input,
                "fout": "",
            }

            # ======================= FIX LATER =======================

            time.sleep(1)
            rpc_client = xmlrpc.client.ServerProxy(f"http://{w.ip}:19921")

            while rpc_client.ping()[1] != "pong":  # type: ignore
                time.sleep(1)

            print(f"Instantiated Mapper: {rpc_client.provision_worker(*args.values())}")

        for m in self.mappers:
            # get provision status:
            key = f"{self.id}/{m.id}/prov_status"
            status = self.etcd_client.get(key)[0].decode()  # type: ignore
            if status != "Provisioned":
                print(f"Map Worker: {m.id} failed to provision")
                # TODO: Reprovision

        def do_map(id, ip):
            rpc_client = xmlrpc.client.ServerProxy(f"http://{ip}:19921")
            return (id, rpc_client.worker_func())

        with ThreadPoolExecutor() as executor:
            for m in self.mappers:
                self.m_funcs += [executor.submit(do_map, m.id, m.ip)]

    def watch_mappers(self):
        raise NotImplementedError

    def watch_reducers(self):
        raise NotImplementedError

    def create_reducers(self):
        for i in range(self.R):
            reducer = self.Worker()
            reducer.id = str(uuid.uuid4())
            reducer.job_id = self.id
            reducer.output = self.obj.output
            self.reducers[i] = reducer
        self.write_workers(self.reducers.values(), "reducer")  # type: ignore

    def create_mappers(self):
        for _ in range(self.M):
            mapper = self.Worker()
            mapper.id = str(uuid.uuid4())
            mapper.job_id = self.id
            self.mappers.append(mapper)
        self.write_workers(self.mappers, "mapper")  # type: ignore

    def shuffle(self):
        self.create_reducers()

        config.load_incluster_config()
        # spin up R reducers
        for i, r in self.reducers.items():

            api_instance = client.CoreV1Api()
            namespace = "default"
            pod_config = self.get_pod_config(r.id, "reducer")
            pod_name = f"distr-reducer-{r.id}"
            try:
                api_response = api_instance.create_namespaced_pod(namespace, pod_config)
            except client.exceptions.ApiException as e:  # type: ignore
                print("Exception when creating pod: %s\n" % e)

            # wait until pod is online

            while (
                api_instance.read_namespaced_pod(
                    name=pod_name, namespace=namespace
                ).status.phase  # type: ignore
                != "Running"
            ):
                time.sleep(0.5)

            # port = self.find_free_port()

            r.ip = self.get_pod_ip(pod_name)

            # port = self.find_free_port()

            # container = docker_client.containers.run(
            #     self.IMAGE,
            #     detach=True,
            #     auto_remove=True,
            #     # user=1000,
            #     ports={"19921/tcp": port},
            #     volumes={r.output: {"bind": r.output, "mode": "rw"}},
            # )

            # r.port = port
            # r.container = container
            # provision worker
            args = {
                "worker_id": r.id,
                "job_id": self.id,
                "worker_type": "reduce",
                "job_obj": self.s,
                "fin": "",
                "fout": r.output,
            }

            rpc_client = xmlrpc.client.ServerProxy(f"http://{r.ip}:19921")
            time.sleep(1)
            while rpc_client.ping()[1] != "pong":  # type: ignore
                time.sleep(1)

            print(
                f"Instantiated Reducer: {rpc_client.provision_worker(*args.values())}"
            )

        for key in self.etcd_client.get_prefix(f"{self.id}/", keys_only=True):
            # df412e0d-d5ba-438d-ae8e-f593802d8052/26437f69-bb20-4ee4-9d5d-9cd717548ed6/map/key_0/t
            chunks = key[1].key.decode().split("/")
            if chunks[2] != "map" or len(chunks) != 5:
                # need only the map keys
                continue

            # build etcd key KEY, what??
            k = str(chunks[4])
            worker = chunks[1]
            hash_res = hash(k) % len(self.reducers)

            # spin up reducer
            reducer = self.reducers[hash_res]

            rpc_client = xmlrpc.client.ServerProxy(f"http://{reducer.ip}:19921")
            rpc_client.add_reducer_key(k)
        print("Shuffling Done")

        def do_reduce(id, ip):
            rpc_client = xmlrpc.client.ServerProxy(f"http://{ip}:19921")
            return (id, rpc_client.worker_func())

        with ThreadPoolExecutor() as executor:
            for r in self.reducers.values():
                self.r_funcs += [executor.submit(do_reduce, r.id, r.ip)]


def main(s: str, m: int, r: int, id: str):
    # Create Job
    job = Job(s, m, r, id)
    print(f"Job: {job.id} Started")
    job.split_file()
    print("Splitting Finished")
    job.instantiate_mapper()

    for future in as_completed(job.m_funcs):
        _ = future.result()
        # print(res)

    for m in job.mappers:
        status = job.etcd_client.get(f"{job.id}/{m.id}/status")  # type: ignore
        print(f"Map Worker {m.id} Status: {status[0].decode()}")  # type: ignore

    job.shuffle()

    for future in as_completed(job.r_funcs):
        _ = future.result()

    for r in job.reducers.values():
        status = job.etcd_client.get(f"{job.id}/{r.id}/status")  # type: ignore
        print(f"Reduce Worker {r.id} Status: {status[0].decode()}")  # type: ignore

    config.load_incluster_config()
    for m in job.mappers:
        cleanup(f"distr-mapper-{m.id}")  # type: ignore
    for r in job.reducers.values():
        cleanup(f"distr-reducer-{r.id}")  # type: ignore
        #     for m in job.mappers:
        #         m.container.stop(timeout=0)  # type: ignore
        #     for r in job.reducers.values():
        #         r.container.stop(timeout=0)  # type: ignore
        #     shutil.rmtree(job.jobpath)


def cleanup(pod, namespace="default"):
    # Create an instance of the CoreV1Api
    api_instance = client.CoreV1Api()

    # Delete the pod
    try:
        api_response = api_instance.delete_namespaced_pod(
            name=pod,
            namespace=namespace,
            body=client.V1DeleteOptions(
                grace_period_seconds=0
            ),  # Specify delete options if needed
        )
        print(f"Pod '{pod}' deleted")  # type: ignore
    except client.exceptions.ApiException as e:  # type: ignore
        print(f"Exception when deleting pod '{pod}': {e}")


if __name__ == "__main__":
    m, r, s, id = sys.argv[1:5]
    # m = 4
    # r = 2
    # s = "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"
    main(s, int(m), int(r), id)  # type: ignore
