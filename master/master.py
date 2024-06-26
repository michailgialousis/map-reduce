import time
import uuid
import sys
import os
import argparse
import subprocess
import etcd3
import math
import dill
import xmlrpc

# not sure if this is the correct host-port
HOSTNAME = "0.0.0.0"
PORT = 19921


class Job:
    class Worker:
        def __init__(self):
            self.status = ""
            self.type: str = ""
            self.id: str = ""
            self.job_id: str = ""
            self.input = None
            self.output = None

    def __init__(self, f, m, r):
        self.etcd_client = etcd3.client()
        self.id = str(uuid.uuid4())
        self.status = "Running"
        self.F = f
        self.R = r
        self.M = m
        self.mappers = []
        self.reducers = []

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

    def instantiate_mapper(self, mapper):
        raise NotImplementedError

    def watch_mappers(self):
        raise NotImplementedError

    def instantiate_reducer(self, reducer):
        raise NotImplementedError

    def watch_reducers(self):
        raise NotImplementedError

    def create_reducers(self):
        for _ in range(self.R):
            reducer = self.Worker()
            reducer.id = str(uuid.uuid4())
            reducer.job_id = self.id
            self.reducers.append(reducer)

    def create_mappers(self):
        for _ in range(self.M):
            mapper = self.Worker()
            mapper.id = str(uuid.uuid4())
            mapper.job_id = self.id
            self.mappers.append(mapper)

    def partition_keys(self):
        keys = {}
        for key, _ in self.etcd_client.get_prefix(f"{self.id}/map"):
            key_decoded = key.decode()
            if "map/key_" in key_decoded:
                key_parts = key_decoded.split("/")
                key_name = key_parts[-1]
                partition = hash(key_name) % self.R
                if partition not in keys:
                    keys[partition] = []
                keys[partition].append(key_name)
        return keys

    def ping_worker(self, worker):
        raise NotImplementedError

    def monitor_workers(self, workers, timeout=5):
        for worker in workers:
            if not self.ping_worker(worker):
                time.sleep(timeout)
                if not self.ping_worker(worker):
                    worker.status = "Failed"
                    self.etcd_client.put(f"{worker.job_id}/{worker.id}/status", "Failed")
                else:
                    worker.status = "Running"
            else:
                worker.status = "Running"

    def reschedule_worker(self, worker):
        new_worker = self.Worker()
        new_worker.id = str(uuid.uuid4())
        new_worker.job_id = self.id
        new_worker.type = worker.type
        new_worker.input = worker.input
        new_worker.output = worker.output

        if worker.type == "map":
            self.mappers.append(new_worker)
            self.instantiate_mapper(new_worker)
        elif worker.type == "reducer":
            # needs to take the partitioned keys from the failed worker somehow or does it
            self.reducers.append(new_worker)
            self.instantiate_reducer(new_worker)


def main(f: str, m: int, r: int):
    # Create Job
    job = Job(f, m, r)
    job.split_file()


if __name__ == "__main__":
    f, m, r = sys.argv[1:4]
    main(f, int(m), int(r))  # type: ignore
