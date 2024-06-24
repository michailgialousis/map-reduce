import etcd3
from collections import defaultdict

client = etcd3.client()
job_id = "1d35ca55-0c68-4abd-8f25-ad98c1679bd3"


reducer_keys = ["frodo", "sam"]
to_reducer = []


# self.etcd_client.put(f"{self.job_id}/{self.id}/map/key_{i}/{kv[0]}", f"{kv[1]}")
# self.etcd_client.put(f"{self.job_id}/{self.id}/map/key_420/frodo, 1)

for k in client.get_prefix(job_id, keys_only=True):
    chunks = k[1].key.decode().split("/")
    if chunks[2] != "map" or len(chunks) != 5:
        # need only the map keys
        continue

    # build etcd key KEY what
    key = chunks[4]
    # check if key is for our reducet
    if key in reducer_keys:
        # if key is for us, rebuilt key
        built_key = "/".join(*[chunks[:6]])
        print(built_key)
        # get value
        value = client.get(built_key)[0].decode()
        # add it to reducer's input
        to_reducer.append((key, value))

print(to_reducer)
