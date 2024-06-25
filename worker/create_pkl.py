import dill
import base64
import pickletools


class Job:
    def __init__(self):
        self.input = ""
        self.output = ""

    # input comes from master
    # user needs to edit this function
    # return type MUST BE a [(K, V)]
    def map(self, fin):
        import re

        with open(fin, "rb") as f:
            data = f.read().decode(errors="replace").splitlines()

        # Match characters that are not word or whitespace
        pattern = r"[^\w\s]"
        # wtf is this lmao
        words = [
            (word.lower(), 2 if word.lower() == "frodo" else 1)
            for string in [re.sub(pattern, "", line.strip()) for line in data]
            for word in string.split()
        ]

        return words[:20_000]

    def reduce(self, input):
        # Group the list by word
        from collections import defaultdict

        word_count_dict = defaultdict(int)

        # Iterate through the list and update the dictionary with word counts
        for word, count in input:
            word_count_dict[word] += int(count)

        word_count_dict = {key: str(value) for key, value in word_count_dict.items()}

        # Print the resulting dictionary
        return list(word_count_dict.items())


job = Job()
# User needs to set input file
# and out directory
job.input = "/tmp/TFOTR.txt"
job.output = "/tmp/out"

pkl = dill.dumps(job)
pickletools.dis(pkl)
pkl_out = base64.b64encode(pkl).decode()
print(pkl_out)
