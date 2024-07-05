import sys

mount_path = "/data/"
print(sys.argv)

file = sys.argv[1]
test = sys.argv[2]
print(file, test)

with open(mount_path+file, "w") as f:
    f.write(f"Wrote through script : {test}\n")

print(f"Wrote timestamp to {mount_path}")