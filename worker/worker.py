from collections import defaultdict
from socketserver import ThreadingMixIn
import dill
import etcd3
import binascii
import base64
import time
import threading
import os
from pathlib import Path
from xmlrpc.server import SimpleXMLRPCServer, SimpleXMLRPCRequestHandler

HOSTNAME = "0.0.0.0"
PORT = 19921


def ping():
    return 0, "pong"


def greedy_consumer():
    time.sleep(10)
    return 0, "slept"


class Worker:
    def __init__(self):
        self.type: str = ""
        self.id: str = ""
        self.job = None
        self.job_id = None
        self.input = None
        self.output = None
        self.reducer_keys: set = set()
        self.etcd_client = etcd3.client(os.environ["etcd_ip"], 2379)

    def add_reducer_key(self, key):
        self.reducer_keys.add(key)
        return 0

    def provision_worker(self, worker_id, job_id, worker_type, job_obj, fin, fout):
        self.id = worker_id
        self.job_id = job_id
        self.input = fin
        self.output = fout
        self.type = worker_type

        try:
            t = base64.b64decode(job_obj)
            self.job = dill.loads(t)
        except binascii.Error:
            return 1, "Base64 Decode Error"
        except EOFError or ValueError or TypeError as e:
            return 1, e

        self.etcd_client.put(f"{self.job_id}/{self.id}/prov_status", "Provisioned")
        self.etcd_client.put(f"{self.job_id}/{self.id}/status", "Idle")
        self.etcd_client.put(f"{self.job_id}/{self.id}/type", f"{self.type}")
        self.etcd_client.put(f"{self.job_id}/{self.id}/input", f"{self.input}")
        self.etcd_client.put(f"{self.job_id}/{self.id}/output", f"{self.output}")

        return 0, self.id

    def worker_func(self):

        self.etcd_client.put(f"{self.job_id}/{self.id}/status", f"Running")

        if self.type is None:
            return 1, "Worker not Provisioned!"

        if self.type == "map":
            # do map
            # return type MUST BE a [(K, V)]
            res: list[tuple] = self.job.map(self.input)  # type: ignore

            # write the number of K,V **__PAIRS__**
            self.etcd_client.put(f"{self.job_id}/{self.id}/map/keys_len", f"{len(res)}")

            for i, kv in enumerate(res):
                self.etcd_client.put(
                    f"{self.job_id}/{self.id}/map/key_{i}/{kv[0]}", f"{kv[1]}"
                )
                # self.etcd_client.put(f"{self.job_id}/{self.id}/map/val_{i}", f"{kv[1]}")

            # no local reduction, do not interfere
            # d = {}

            # for chunk in res:
            #     k, v = chunk[0], chunk[1]
            #     if d.get(k) is None:
            #         d[k] = []
            #     d[k].append(v)

            # for k, vs in d.items():
            #     for i, v in enumerate(vs):
            #         self.etcd_client.put(
            #             f"{self.job_id}/{self.id}/map/keys/{k}/{i}", f"{v}"
            #         )

        elif self.type == "reduce":

            # get all keys of the current job
            # accumulate keys based on key given out by shufler
            to_reducer = []

            for k in self.etcd_client.get_prefix(self.job_id, keys_only=True):
                chunks = k[1].key.decode().split("/")
                if chunks[2] != "map" or len(chunks) != 5:
                    # need only the map keys
                    continue

                # build etcd key KEY what
                key = chunks[4]
                # check if key is for our reducer
                if key in self.reducer_keys:
                    # if key is for us, rebuilt key
                    built_key = "/".join(chunks)
                    # get value
                    value = self.etcd_client.get(built_key)[0].decode()  # type: ignore
                    # add it to reducer's input
                    to_reducer.append((key, value))

            res = self.job.reduce(to_reducer)  # type: ignore

            out_dir = os.path.join(os.path.normpath(self.output), self.job_id, "")  # type: ignore
            os.makedirs(out_dir, exist_ok=True)

            out_file = os.path.join(out_dir, self.id)

            with open(out_file, "w") as f:
                for tup in res:
                    f.write(",".join(x for x in tup))
                    f.write("\n")
        else:
            raise NotImplementedError

        self.etcd_client.put(f"{self.job_id}/{self.id}/status", f"Done")
        return "done"


# class RequestHandler(SimpleXMLRPCRequestHandler):
#     rpc_paths = ("/RPC2",)
#     pass


class SimpleThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    rpc_paths = ("/RPC2",)
    pass


# run server
def run_rpc_server(host=HOSTNAME, port=PORT):
    server_addr = (host, port)
    server = SimpleThreadedXMLRPCServer(server_addr)
    server.register_introspection_functions()
    server.register_instance(Worker())
    server.register_function(ping)
    server.register_function(greedy_consumer)

    print("Server thread started. Testing server ...")
    print(f"listening on {host=} {port=}")

    server.serve_forever()


if __name__ == "__main__":
    run_rpc_server()
