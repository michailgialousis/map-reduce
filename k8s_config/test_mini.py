import subprocess

def run_command(command):
    """
    Runs a shell command and returns the output.
    """
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"Command failed: {result.stderr}")
    return result.stdout


# Check the status of the Pod
print("Getting Pod status...")
pod_status = run_command("kubectl get pods")
print(pod_status)

# Copy a script to the Pod
print("Copying script to the Pod...")
copy_script_output = run_command("kubectl cp write_sfs.py python-writer-pod:/data/write_sfs.py")
print(copy_script_output)

# Execute the script inside the Pod
print("Executing script inside the Pod...")
exec_script_output = run_command("kubectl exec -it python-writer-pod -- python /data/write_sfs.py")
print(exec_script_output)
#  kubectl exec -it shared-file-system-pod -- ls
# Verify the content of the output file
print("Verifying the content of the output file...")
verify_output = run_command("kubectl exec -it python-writer-pod -- cat /data/test.txt")
print(verify_output)