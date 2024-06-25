import threading
import etcd3
import binascii
import marshal, types
import base64
from xmlrpc.server import SimpleXMLRPCServer, SimpleXMLRPCRequestHandler

HOSTNAME = "0.0.0.0"
PORT = 19921


class Worker:
    def __init__(self):
        self.type: str = None
        self.id: str = None
        self._func: function = None
        self.etcd_client = etcd3.client(host="127.0.0.1", port=2379)

    def provision_worker(self, id, worker_type, func):
        self.id = id
        self.type = worker_type

        try:
            t = base64.b64decode(func)
            code = marshal.loads(t)
        except binascii.Error:
            return 1, "Base64 Decode Error"
        except EOFError or ValueError or TypeError as e:
            return 1, e

        self._func = types.FunctionType(code, {}, f"worker_{self.type}")

        self.etcd_client.put(f"{self.id}/prov_status", "Provisioned!")
        self.etcd_client.put(f"{self.id}/status", "Idle")

        return 0

    def worker_func(self, x):

        self.etcd_client.put(f"{self.id}/status", f"Running {self.type} Task")

        if self.type is None:
            return 1, "Worker not Provisioned!"

        # TODO: Make this function accept variadic arguments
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
            # do reduce
            self._func(x)
            raise NotImplementedError

        self.etcd_client.put(f"{self.id}/status", f"Finished {self.type} Task")
        return res


class RequestHandler(SimpleXMLRPCRequestHandler):
    rpc_paths = ("/RPC2",)


server = SimpleXMLRPCServer((HOSTNAME, PORT), requestHandler=RequestHandler)

server.register_introspection_functions()
server.register_instance(Worker())
print(f"Staring server {server=}")
server.serve_forever()
