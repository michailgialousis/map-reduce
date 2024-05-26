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
            res = self._func(x)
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
