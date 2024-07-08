import os
from datetime import datetime

# Define the path to the mounted volume
mount_path = "/data/"

# Write the current date and time to the file
with open(mount_path+"test.txt", "w") as f:
    f.write(f"meeoamaeomofaemoaemoaemfaoemfeaomfaeoafemfoeamaoefmfaoem {datetime.now()}\n")

print(f"Wrote timestamp to {mount_path}")
