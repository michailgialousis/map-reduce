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
import docker
import base64
import xmlrpc.client
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing


class Job:
    IMAGE = "distr_worker"

    class Worker:
        def __init__(self):
            self.port = -1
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
        self.etcd_client = etcd3.client(
            grpc_options={"grpc.MaxCallRecvMsgSize": 19733948}.items()
        )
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
        docker_client = docker.from_env()

        for w in self.mappers:
            port = self.find_free_port()

            container = docker_client.containers.run(
                self.IMAGE,
                detach=True,
                auto_remove=True,
                ports={"19921/tcp": port},
                volumes={w.input: {"bind": w.input, "mode": "ro"}},
            )
            # provision worker
            args = {
                "worker_id": w.id,
                "job_id": self.id,
                "worker_type": "map",
                "job_obj": self.s,
                "fin": w.input,
                "fout": "",
            }

            w.port = port
            w.container = container

            time.sleep(1)
            rpc_client = xmlrpc.client.ServerProxy(f"http://localhost:{port}")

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

        def do_map(id, port):
            rpc_client = xmlrpc.client.ServerProxy(f"http://localhost:{port}")
            return (id, rpc_client.worker_func())

        with ThreadPoolExecutor() as executor:
            for m in self.mappers:
                self.m_funcs += [executor.submit(do_map, m.id, m.port)]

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
        docker_client = docker.from_env()
        self.create_reducers()
        # spin up R reducers
        for i, r in self.reducers.items():
            port = self.find_free_port()

            container = docker_client.containers.run(
                self.IMAGE,
                detach=True,
                auto_remove=True,
                # user=1000,
                ports={"19921/tcp": port},
                volumes={r.output: {"bind": r.output, "mode": "rw"}},
            )

            r.port = port
            r.container = container
            # provision worker
            args = {
                "worker_id": r.id,
                "job_id": self.id,
                "worker_type": "reduce",
                "job_obj": self.s,
                "fin": "",
                "fout": r.output,
            }

            time.sleep(1)
            rpc_client = xmlrpc.client.ServerProxy(f"http://localhost:{port}")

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

            # build etcd key KEY what
            k = str(chunks[4])
            worker = chunks[1]
            hash_res = hash(k) % len(self.reducers)

            # spin up reducer
            reducer = self.reducers[hash_res]

            rpc_client = xmlrpc.client.ServerProxy(f"http://localhost:{reducer.port}")
            rpc_client.add_reducer_key(k)
        print("Shuffling Done")

        def do_reduce(id, port):
            rpc_client = xmlrpc.client.ServerProxy(f"http://localhost:{port}")
            return (id, rpc_client.worker_func())

        with ThreadPoolExecutor() as executor:
            for r in self.reducers.values():
                self.r_funcs += [executor.submit(do_reduce, r.id, r.port)]


def main(s: str, m: int, r: int, id: str):
    # Create Job
    try:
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

    finally:
        for m in job.mappers:
            m.container.stop(timeout=0)  # type: ignore
        for r in job.reducers.values():
            r.container.stop(timeout=0)  # type: ignore
        shutil.rmtree(job.jobpath)


if __name__ == "__main__":
    m, r, s, id = sys.argv[1:5]
    # m = 4
    # r = 2
    # s = "gASVlAgAAAAAAACMCmRpbGwuX2RpbGyUjAxfY3JlYXRlX3R5cGWUk5QoaACMCl9sb2FkX3R5cGWUk5SMBHR5cGWUhZRSlIwDSm9ilGgEjAZvYmplY3SUhZRSlIWUfZQojApfX21vZHVsZV9flIwIX19tYWluX1+UjAhfX2luaXRfX5RoAIwQX2NyZWF0ZV9mdW5jdGlvbpSTlChoAIwMX2NyZWF0ZV9jb2RllJOUKEMEAgEOAZRLAUsASwBLAUsCSwNDIJcAZAF8AF8AAAAAAAAAAABkAXwAXwEAAAAAAAAAAHkAlE6MAJSGlIwFaW5wdXSUjAZvdXRwdXSUhpSMBHNlbGaUhZSMMS9ob21lL2Nhbm9wdXMvZGV2L21hcF9yZWR1Y2Uvd29ya2VyL2NyZWF0ZV9wa2wucHmUaBCMDEpvYi5fX2luaXRfX5RLB0MQgADYFReIBIwK2BYYiASNC5RDAJQpKXSUUpRjX19idWlsdGluX18KX19tYWluX18KaBBOTnSUUpR9lH2UKIwPX19hbm5vdGF0aW9uc19flH2UjAxfX3F1YWxuYW1lX1+UaB91hpRijANtYXCUaBIoaBQoQyYCAQgCGgFc/xAEBARc/hACAgEe/QYDAv5Q/wIBAv8IBgr0HAgK/pRLAksASwBLCksJSwNCvAEAAJcAZAFkAGwAfQJ0AwAAAAAAAAAAfAFkAqsCAAAAAAAANQB9A3wDagUAAAAAAAAAAAAAAAAAAAAAAACrAAAAAAAAAGoHAAAAAAAAAAAAAAAAAAAAAAAAZAOsBKsBAAAAAAAAagkAAAAAAAAAAAAAAAAAAAAAAACrAAAAAAAAAH0EZABkAGQAqwIAAAAAAAABAGQFfQV/BEQAjwZjAmcAYwJdIwAAfQZ8AmoLAAAAAAAAAAAAAAAAAAAAAAAAfAVkBnwGag0AAAAAAAAAAAAAAAAAAAAAAACrAAAAAAAAAKsDAAAAAAAAkQKMJQQAYwJ9BkQAjwePCGMDZwBjAl0+AAB9B3wHag8AAAAAAAAAAAAAAAAAAAAAAACrAAAAAAAAAEQAXSkAAH0IfAhqEQAAAAAAAAAAAAAAAAAAAAAAAKsAAAAAAAAAfAhqEQAAAAAAAAAAAAAAAAAAAAAAAKsAAAAAAAAAZAdrKAAAcgJkCG4BZAlmApEDjCsEAIxABAB9CX0HfQh8CWQAZAoaAFMAIwAxAHMBdwIBAFkAAQABAIyIeANZAHcBYwIBAGMCfQZ3AGMCAQBjA30IfQd3AJQoTksAjAJyYpSMB3JlcGxhY2WUjAZlcnJvcnOUhZSMB1teXHdcc12UaBeMBWZyb2RvlEsCSwFNiBN0lCiMAnJllIwEb3BlbpSMBHJlYWSUjAZkZWNvZGWUjApzcGxpdGxpbmVzlIwDc3VilIwFc3RyaXCUjAVzcGxpdJSMBWxvd2VylHSUKGgcjANmaW6UaDaMAWaUjARkYXRhlIwHcGF0dGVybpSMBGxpbmWUjAZzdHJpbmeUjAR3b3JklIwFd29yZHOUdJRoHmgsjAdKb2IubWFwlEsOQ9uAANsIEeQNEZAjkHSLX/AAAQlCAaAB2BMUlzaRNpM4lz+RP6gpkD/TEzTXEz/REz/TE0GIRPcDAQlCAfAIABMdiAfwCABKAU4B1hpOwBSYMp82mTagJ6gyqHSveql6q3zVGzzSGk73BQQRCuAQFtgYHp8MmQybDvIHBBEK8AYAERXwBQAOEo9aiVqLXKAEpwqhCqMMsAfSIDeZMbhR0gw/8AMEEQrYDD/wAwQRCogF8QAEEQrwDAAQFZBWkGWIfdAIHPcZAQlCAfAAAQlCAfzyEAAbTwH58wUEEQqUQxiRL0MHA8EOKEMTBME8QQNDGAbDBwVDEAeUKSl0lFKUY19fYnVpbHRpbl9fCl9fbWFpbl9fCmgsTk50lFKUfZR9lChoKH2UaCpoSXWGlGKMBnJlZHVjZZRoEihoFChDEAICDAIYAxABLv8CA1gDNv2USwJLAEsASwhLCEsDQ/yXAGQBZAJsAG0BfQIBAAIAfAJ0BAAAAAAAAAAAqwEAAAAAAAB9A3wBRABdGwAAXAIAAH0EfQV8A3wEeAJ4AhkAAAB0BQAAAAAAAAAAfAWrAQAAAAAAAHoNAABjA2MCPAAAAIwdBAB8A2oHAAAAAAAAAAAAAAAAAAAAAAAAqwAAAAAAAABEAI8GjwdjA2kAYwJdEQAAXAIAAH0GfQd8BnQJAAAAAAAAAAB8B6sBAAAAAAAAkwKMEwQAfQN9Bn0HdAsAAAAAAAAAAHwDagcAAAAAAAAAAAAAAAAAAAAAAACrAAAAAAAAAKsBAAAAAAAAUwBjAgEAYwN9B30GdwCUTksAjAtkZWZhdWx0ZGljdJSFlIeUKIwLY29sbGVjdGlvbnOUaFeMA2ludJSMBWl0ZW1zlIwDc3RylIwEbGlzdJR0lChoHGgZaFeMD3dvcmRfY291bnRfZGljdJRoRowFY291bnSUjANrZXmUjAV2YWx1ZZR0lGgeaFSMCkpvYi5yZWR1Y2WUSx9Df4AA5Qgr4RolpGPTGiqID/AGABwh8gABCTCJS4hEkCXYDBuYRNMMIaRTqBWjWtEML9QMIfADAQkw8AYAPk0B1z1S0T1S0z1U1xpVqXqoc7BFmDOkA6BFowqZP9AaVYgP0RpV9AYAEBSQT9cUKdEUKdMUK9MPLNAILPnzBwAbVgGUQwbBBhZBOAaUKSl0lFKUY19fYnVpbHRpbl9fCl9fbWFpbl9fCmhUTk50lFKUfZR9lChoKH2UaCpoZXWGlGKMB19fZG9jX1+UTowNX19zbG90bmFtZXNfX5RdlHV0lFKUjAhidWlsdGluc5SMB3NldGF0dHKUk5RodGgqaAiHlFIwKYGUfZQoaBmMDi90bXAvVEZPVFIudHh0lGgajAgvdG1wL291dJR1Yi4="
    main(s, int(m), int(r), id)  # type: ignore
