import etcd3
from collections import defaultdict

client = etcd3.client()
job_id = "bd0980cb-5353-44a3-b92d-761b7b1844c3"

reducer_keys = [str(x) for x in [1, 3, 4, 6, 9, 10]]
to_reducer = []

for k in client.get_prefix(job_id, keys_only=True):
    chunks = k[1].key.decode().split("/")
    if chunks[2] != "map" or len(chunks) != 6:
        # need only the map keys
        continue

    key = chunks[4]
    # check if key is for our reducet
    if key in reducer_keys:
        # if key is for us, rebuilt key
        built_key = "/".join(*[chunks[:6]])
        # get value
        value = client.get(built_key)[0].decode()
        # add it to reducer's input
        to_reducer.append((key, value))

d = defaultdict(list)

for k, v in to_reducer:
    d[k].append(v)

to_reducer = list(d.items())
print(to_reducer)
