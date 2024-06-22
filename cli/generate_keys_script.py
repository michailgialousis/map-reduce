import string
from typing import List

import etcd3
import random

# client.get(f"{worker_id}/status")
client = etcd3.client()

letters = string.ascii_letters


# print(letters)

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


def generate_word(word_len: int) -> str:
    return "".join([random.choice(letters) for _ in range(word_len)])


def generate_words(word_len, words_amount) -> list[(str, int)]:
    return [(generate_word(word_len), 1) for _ in range(words_amount)]


if __name__ == '__main__':
    uuid = "1004"
    print("Generating keys...")
    generate_keys("mapper", uuid)
    print("Done!")

    print("Reading existing keys...")
    read_keys(uuid)
    print("Done!")
