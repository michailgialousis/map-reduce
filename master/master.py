import uuid
import sys
import os
import argparse
import subprocess
import etcd3
import math
import dill
import docker
import xmlrpc
import socket
from contextlib import closing


class Job:
    IMAGE = "distr_worker"

    class Worker:
        def __init__(self):
            self.status = ""
            self.type: str = ""
            self.id: str = ""
            self.job_id: str = ""
            self.input = None
            self.output = None

    def __init__(self, f, m, r):
        self.id = str(uuid.uuid4())
        self.status = "Running"
        self.F = f
        self.R = r
        self.M = m
        self.etcd_client = etcd3.client()
        self.mappers: list[self.Worker] = []
        self.reducers = []

    @staticmethod
    def find_free_port():
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
            s.bind(("", 0))
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            return s.getsockname()[1]

    def split_file(self):
        fsize = os.path.getsize(self.F)
        chunk_size = fsize // self.M
        remainder = fsize % self.M

        self.create_mappers()

        with open(self.F, "rb") as f:
            for i, mapper in enumerate(self.mappers):
                bytes_read = f.read(
                    chunk_size + remainder if (i == chunk_size - 1) else chunk_size
                )
                filename = f"{os.path.basename(self.F)}_{mapper.id}"
                split = os.path.join(os.path.dirname(self.F), filename)
                mapper.input = split
                with open(split, "wb") as g:
                    g.write(bytes_read)

    def instantiate_mapper(self):
        docker_client = docker.from_env()
        port = self.find_free_port()

        container = docker_client.containers.run(
            self.IMAGE, detatch=True, ports={"19921/tcp": port}
        )

        for w in self.mappers:
            # provision worker
            args = {
                "worker_id": str(uuid.uuid4()),
                "job_id": self.id,
                "worker_type": "map",
                "job_obj": "",
                "fin": w.input,
                "fout": "",
            }

    def watch_mappers(self):
        raise NotImplementedError

    def instantiate_reducer(self):
        raise NotImplementedError

    def watch_reducers(self):
        raise NotImplementedError

    def create_reducers(self):
        raise NotImplementedError

    def create_mappers(self):
        for _ in range(self.M):
            mapper = self.Worker()
            mapper.id = str(uuid.uuid4())
            mapper.job_id = self.id
            self.mappers.append(mapper)


def main(f: str, m: int, r: int):
    # Create Job
    job = Job(f, m, r)
    job.split_file()


if __name__ == "__main__":
    f, m, r = sys.argv[1:4]
    main(f, int(m), int(r))  # type: ignore
