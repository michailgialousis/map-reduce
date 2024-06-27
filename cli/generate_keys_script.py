import string
import etcd3
import random

# client = etcd3.client()
client = etcd3.client(host="127.0.0.1", port=58317)

letters = string.ascii_letters


# job_1/worker_1001/type/map
# 1/worker_1001/status/Running Mapping Task
# 1/worker_1001/keys/len/3
# 1/worker_1001/key1/value1
# 1/worker_1001/key2/value2
# 1/worker_1001/key3/value3


def read_keys(worker_uuid: str):
    keys_amount = client.get(f"{worker_uuid}/keys/len/")
    from_etcd_keys = client.get(f"{worker_uuid}/")

    print(keys_amount)
    print(from_etcd_keys)


def generate_keys(worker_type: str, worker_uuid: str):
    words = generate_words(word_len=5, words_amount=5)
    print(words)

    for key, value in words:
        print(key, value)
        client.put(f"{worker_uuid}/{key}", str(value))

    client.put(f"{worker_uuid}/type/", worker_type)
    client.put(f"{worker_uuid}/keys/len/", str(len(words)))


def populate_etcd_keys():
    job_ids = ["job1", "job2", "job3", "job4", "job5"]

    for job_id in job_ids:
        # worker_amount = random.randint(3, 5)
        worker_amount = 3
        for i in range(worker_amount):
            worker_name = f"worker_100{i}"
            # key_value_amount = random.randint(3, 5)
            key_value_amount = 4
            for j in range(key_value_amount):
                key_name = f"key_{j}"
                value_name = f"value_{j}"

                client.put(f"{job_id}/{worker_name}/{key_name}/", generate_word(5))
                client.put(f"{job_id}/{worker_name}/{value_name}/", str(random.randint(1, 4)))

            client.put(f"{job_id}/{worker_name}/keys/len/", str(key_value_amount))
            client.put(f"{job_id}/{worker_name}/type/", "mapper")
            client.put(f"{job_id}/{worker_name}/status/", "Running Mapping Task")
        client.put(f"{job_id}/workers/len/", str(worker_amount))
        client.put(f"{job_id}/status/", "Running")


def generate_word(word_len: int) -> str:
    return "".join([random.choice(letters) for _ in range(word_len)])


def generate_words(word_len, words_amount) -> list[(str, int)]:
    return [(generate_word(word_len), 1) for _ in range(words_amount)]


if __name__ == '__main__':
    populate_etcd_keys()
