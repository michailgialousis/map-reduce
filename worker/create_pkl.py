import dill
import base64
import pickletools


class Job:
    def __init__(self):
        self.input = None
        self.output = None

    # input comes from master
    # user needs to edit this function
    # return type MUST BE a [(K, V)]
    def map(self, input):
        data = [int(x.strip()) for x in open(input, "r").readlines()]
        res = [(x, x**2) for x in data]
        print(res)
        return res

    # [('1', ['1']), ('10', ['100']), ('3', ['9']), ('4', ['16']), ('6', ['36']), ('9', ['81'])]
    def reduce(self, input):
        # sum all powers of two
        s = 0
        for v in input:
            po = int(v[1][0])
            s += po

        return s


job = Job()
# User needs to set input file
# and out directory
job.input = "/tmp/test"
job.output = "/tmp/out"

pkl = dill.dumps(job)
pkl_out = base64.b64encode(pkl).decode()
print(pkl_out)
