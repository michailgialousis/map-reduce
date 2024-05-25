import threading
import marshal, types
import base64
from xmlrpc.server import SimpleXMLRPCServer, SimpleXMLRPCRequestHandler

HOSTNAME = "0.0.0.0"
PORT = 19921


class Worker:
    def __init__(self):
        self.type: str = ""
        self._map: function = None
        self._reduce: function = None

    def register_map(self, f: str):
        t = base64.b64decode(f)
        code = marshal.loads(t)
        self._map = types.FunctionType(code, globals(), "worker_map")
        return 0

    def register_reduce(self, f: str):
        t = base64.b64decode(f)
        code = marshal.loads(t)
        self._reduce = types.FunctionType(code, globals(), "worker_reduce")
        return 0

    def worker_map(self, x):
        if self._map is None:
            return 1, "Unregistered worker map function!"
        ret = self._map(x)
        return ret

    def worker_reduce(self, x):
        if self._reduce is None:
            return 1, "Unregistered worker reduce function!"
        ret = self._reduce(x)
        return ret


class RequestHandler(SimpleXMLRPCRequestHandler):
    rpc_paths = ("/RPC2",)


server = SimpleXMLRPCServer((HOSTNAME, PORT), requestHandler=RequestHandler)

server.register_introspection_functions()
server.register_instance(Worker())
print(f"Staring server {server=}")
server.serve_forever()
