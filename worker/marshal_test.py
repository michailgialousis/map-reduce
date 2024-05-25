import marshal
import base64


def map(x: int):
    return x**x


print(base64.b64encode(marshal.dumps(map.__code__)).decode())
