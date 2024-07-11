import click
import requests
import etcd3
import os
import shlex
import uuid

import subprocess
from dotenv import load_dotenv, set_key
from datetime import datetime, timedelta
from kubernetes import client, config, stream
from kubernetes.client import (
    V1Pod,
    V1ObjectMeta,
    V1PodSpec,
    V1Container,
    V1PersistentVolumeClaimVolumeSource,
    V1VolumeMount,
    V1Volume,
    V1HostPathVolumeSource,
)

# import master.master as master


class SessionChecker:
    def __init__(self):
        self.ENV_FILE = ".env"
        self.TOKEN_KEY = "MY_TOKEN"
        self.LAST_INTERACTION_KEY = "LAST_INTERACTION"
        self.TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
        load_dotenv()

    def get_last_interaction(self):
        last_interaction_str = os.getenv(self.LAST_INTERACTION_KEY)
        if last_interaction_str:
            return datetime.strptime(last_interaction_str, self.TIME_FORMAT)
        return None

    def save_last_interaction(self) -> None:
        now = datetime.now().strftime(self.TIME_FORMAT)
        set_key(self.ENV_FILE, self.LAST_INTERACTION_KEY, now)

    def can_run_again(self) -> bool:
        last_interaction = self.get_last_interaction()
        if last_interaction:
            if datetime.now() - last_interaction > timedelta(minutes=10):
                return False
        return True

    def get_token(self):
        return os.getenv(self.TOKEN_KEY) if os.path.isfile(self.ENV_FILE) else ""

    def save_token(self, token) -> None:
        set_key(self.ENV_FILE, self.TOKEN_KEY, token)
        self.save_last_interaction()

    def logout(self) -> bool:
        if os.path.exists(self.ENV_FILE):
            os.remove(self.ENV_FILE)
            return True
        return False


config.load_kube_config()
# client = etcd3.client()
etcd_client = etcd3.client()
session_checker = SessionChecker()


class BadCredentialsException(Exception):
    """Exception raised for invalid credentials"""

    def __str__(self):
        return "BadCredentialsException: Invalid credentials"


class CredentialExistsException(Exception):
    """Exception raised for credentials already existing"""

    def __str__(self):
        return "CredentialExistsException: Invalid credentials"


class BadIDException(Exception):
    """Exception raised for bad id given"""

    def __str__(self):
        return "BadIDException: Invalid id provided."


class Config(object):
    def __init__(self):
        self.user_logged: bool = False
        self.token: str = ""


pass_config = click.make_pass_decorator(Config, ensure=True)


@click.group()
@pass_config
def cli(config):
    """
    1. Run map/reduce tasks (jobs)\n
    2. Show information on specific running job or all jobs (jobs)\n
    3. Admin management info (admin)
    """

    # click.echo("INF-419 Principles of Distributed Systems Class Project 2024")
    # click.echo("Implementation of Map-Reduce on Kubernetes")
    if not session_checker.can_run_again():
        click.echo("Session token expired, login again.")
        session_checker.logout()
        exit(1)


@cli.command()
@pass_config
def logout(config) -> None:
    """
    Log out user, delete session token
    """

    # if os.path.exists(ENV_FILE):
    #     os.remove(ENV_FILE)
    #     click.echo("Logged out successfully...")

    if session_checker.logout():
        click.echo("Logged out successfully...")
    else:
        click.echo("Logout failed...")


@cli.command()
@click.option("--name", prompt="Username", help="The name of the user", required=True)
@click.option(
    "--passw",
    prompt="Password",
    hide_input=True,
    help="The password of the user",
    required=True,
)
@pass_config
def login(config, name: str, passw: str) -> None:
    """
    User authentication with given credentials
    """

    # Get a user token all other services in the system will use this token.
    # New users shall be created by the Authentication Service and will have a unique username.

    try:
        data = {"username": name, "password": passw}

        response = requests.post(
            url="http://127.0.0.1:5000/login",
            headers={"Content-Type": "application/json"},
            json=data,
        )

        # click.echo(response.status_code)

        if response.status_code != 200:
            raise BadCredentialsException

        # click.echo(f"Username: {name} - Password: {passw} - Token: {response.json()['token']}")

        session_checker.save_token(response.json()["token"])
        click.echo(f"User [{name}] successfully logged in...")

    except BadCredentialsException as e:
        print(e)


@cli.group()
@pass_config
def jobs(config) -> None:
    """
    Job management commands
    """
    pass


def get_service_ip(service_name, namespace="default"):
    # Load the kubeconfig file
    config.load_kube_config()

    # Create an instance of the API class
    v1 = client.CoreV1Api()

    # Get the service details
    try:
        service = v1.read_namespaced_endpoints(service_name, namespace)
        return service.subsets[0].addresses[0].ip  # type: ignore
    except client.exceptions.ApiException as e:  # type: ignore
        if e.status == 404:
            print(f"Service '{service_name}' not found in namespace '{namespace}'")
        else:
            print(f"An error occurred: {e}")

    return None


@jobs.command()
@click.option(
    "-m",
    type=int,
    default="-",
    help="The amount of workers to spin up for map job.",
    required=True,
)
@click.option(
    "-r",
    type=int,
    default="-",
    help="The amount of workers to spin up for reduce job.",
    required=True,
)
@click.option(
    "-i",
    type=str,
    default="-",
    help="The input pickle file for the map/reduce functions for the job.",
    required=True,
)
@pass_config
def run(_, i: str, m: int, r: int) -> None:
    """
    [-m=<mapper_amount>] : amount of mappers to spinup\n
    [-r=<reducer_amount>] : amount of reduces to spinup\n
    [-i=<base64_encoded_string>] : base64 encoded pickle file for the map/reduce functions for the job.
    """
    # click.echo(f"Mappers : {m} - Reducers : {r} - Byte Code String : {i=}")
    config.load_kube_config()

    job_id = str(uuid.uuid4())
    cmd = shlex.split(f"python app/master.py {m} {r} {i} {job_id}")
    # cmd = shlex.split("sleep 3600")
    api_instance = client.CoreV1Api()
    namespace = "default"

    etcd_ip = get_service_ip("etcd")
    etcd_ip_env = [client.V1EnvVar(name="etcd_ip", value=etcd_ip)]

    pod = V1Pod(
        api_version="v1",
        kind="Pod",
        metadata=V1ObjectMeta(name=f"distr-master-{job_id}"),
        spec=V1PodSpec(
            service_account_name="pod-master-sa",
            restart_policy="Never",
            containers=[
                V1Container(
                    name=f"distr-master-{job_id}",
                    env=etcd_ip_env,
                    image="c4n0pus/distr-master",
                    command=cmd,
                    volume_mounts=[
                        V1VolumeMount(name="sfs-storage", mount_path="/tmp")
                    ],
                )
            ],
            volumes=[
                V1Volume(
                    name="sfs-storage",
                    persistent_volume_claim=V1PersistentVolumeClaimVolumeSource(
                        claim_name="sfs-pvc"
                    ),
                )
            ],
        ),
    )

    try:
        _ = api_instance.create_namespaced_pod(namespace, pod)
        click.echo("Pod created!")
        click.echo(f"New Job Spawned: {job_id}")
    except client.exceptions.ApiException as e:  # type: ignore
        click.echo("Exception when creating pod: %s\n" % e)

    # Command to write data to the file in the mounted volume

    # command = shlex.split("/bin/sh -c 'ls -la /data'")

    # response = stream.stream(
    #     api_instance.connect_get_namespaced_pod_exec,
    #     f"distr-master-{job_id}",
    #     namespace,
    #     command=command,
    #     stderr=True,
    #     stdin=False,
    #     stdout=True,
    #     tty=False,
    # )

    # print("Response: ", response)


@jobs.command()
@click.option(
    "--jid",
    help="Job ID for the job you want information displayed.",
    type=str,
    required=False,
)
def show(jid: str) -> None:
    """
    [--jid=<job_id>] : Shows one current running jobs with job id = <job_id>
    """
    # job = get_job_by_id(jid)
    # worker_ids = job.worker_ids

    # etcd_client.get_prefix(self.job_id, keys_only=True)

    # /job_id/type/type_i/uuid
    # /job_id/type/type_i/uuid

    # Search for mappers
    for m in etcd_client.get_prefix(f"{jid}/mapper"):
        try:
            m_uuid = m[0].decode()

            key = f"{jid}/{m_uuid}/status"
            m_status = etcd_client.get(key)[0].decode()  # type: ignore
            print(f"Mapper {m_uuid} w/ Status {m_status}")
        except AttributeError:
            pass

    for r in etcd_client.get_prefix(f"{jid}/reducer"):
        try:
            r_uuid = r[0].decode()
            r_status = etcd_client.get(f"{jid}/{r_uuid}/status")[0].decode()  # type: ignore

            print(f"Reducer {r_uuid} w/ Status {r_status}")
        except AttributeError:
            continue

    # worker_amount = int(client.get(f"{jid}/workers/len/")[0])
    # status = client.get(f"{jid}/status/")[0].decode("utf-8")
    # click.echo("JOB ID | WORKER AMOUNT |  STATUS ")
    # click.echo(f"{jid: >6} | {worker_amount: >13} | {status: >8}")
    # click.echo("Workers:\n---------------------------------------------")
    # for i in range(worker_amount):
    #     worker_name = f"worker_100{i}"
    #     key_value_amount = int(client.get(f"{jid}/{worker_name}/keys/len/")[0].decode("utf-8"))
    #     status = client.get(f"{jid}/{worker_name}/status/")[0].decode("utf-8")
    #     worker_type = client.get(f"{jid}/{worker_name}/type/")[0].decode("utf-8")
    #
    #     click.echo(
    #         f"Worker : {worker_name} - <key,value> amount : {key_value_amount} - status : {status} - type : {worker_type}")
    #     for j in range(key_value_amount):
    #         key = client.get(f"{jid}/{worker_name}/{f"key_{j}"}/")[0].decode("utf-8")
    #         value = client.get(f"{jid}/{worker_name}/{f"value_{j}"}/")[0].decode("utf-8")
    #
    #         click.echo(f"key : {key} | value : {value}")
    #     click.echo("---------------------------------------------")

    session_checker.save_last_interaction()


# @jobs.command()
# def show_all() -> None:
#     """
#     Show all current running jobs
#     """
#     job_ids = get_job_ids()

#     click.echo("JOB ID | WORKER AMOUNT |  STATUS ")
#     click.echo("-" * 36)
#     for job_id in job_ids:
#         worker_amount = int(etcd_client.get(f"{job_id}/workers/len/")[0])

#         status = etcd_client.get(f"{job_id}/status/")[0].decode("utf-8")

#         click.echo(f"{job_id: >6} | {worker_amount: >13} | {status: >8}")

#     session_checker.save_last_interaction()


def get_job_ids() -> list[str]:
    return ["job1", "job2", "job3", "job4", "job5"]


@cli.group()
@pass_config
def admin(config) -> None:
    """
    System administration
    """
    pass


@admin.command()
@click.option("--name", prompt="Username", help="The name of the user", required=True)
@click.option("--email", prompt="Email", help="The email of the user", required=True)
@click.option(
    "--passw",
    prompt="Password",
    hide_input=True,
    help="The password of the user",
    required=True,
)
@click.option("-a", is_flag=True, default=False)
@pass_config
def create_user(config, name: str, email: str, passw: str, a: bool) -> None:
    """
    Creates user
    """
    role = "admin" if a else "plain"

    try:
        data = {"username": name, "email": email, "password": passw, "role": role}

        token = session_checker.get_token()

        response = requests.post(
            url="http://127.0.0.1:5000/register",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
            json=data,
        )

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadCredentialsException

        click.echo(f"{role.capitalize()} User successfully created...")
        click.echo(f"Username: {name} - Role: {role}")

    except CredentialExistsException as e:
        click.echo("Username and/or Email already exists...")
    session_checker.save_last_interaction()


@admin.command()
@click.option(
    "--user_id",
    "--id",
    prompt="ID",
    type=int,
    help="The id of the user you want to edit",
    required=True,
)
def delete_user(user_id: int) -> None:
    """
    Deletes user with specified user id
    """
    try:
        data = {"id": user_id}
        token = session_checker.get_token()
        response = requests.delete(
            url="http://127.0.0.1:5000/delete_user",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
            json=data,
        )

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadIDException

        click.echo("User successfully deleted...")

    except BadIDException as e:
        print(e)
    session_checker.save_last_interaction()


# client.get(f"{worker_id}/status")


@admin.command()
def show_users() -> None:
    """
    Shows all users
    """
    try:
        token = session_checker.get_token()
        response = requests.get(
            "http://127.0.0.1:5000/users", headers={"Authorization": f"Bearer {token}"}
        )

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadCredentialsException

        click.echo(
            "ID    |  Name                |  Email               | Role          "
            "\n---------------------------------------------------------"
        )

        for user in response.json():
            click.echo(
                f"{user['id'] : 5} | {user['username'] : <20} | {user['email'] : <20} | {user['role'] : <10}"
            )
    except BadCredentialsException as e:
        print(e)

    session_checker.save_last_interaction()


@admin.command()
@click.option(
    "--user_id",
    "--id",
    prompt="ID",
    type=int,
    help="The id of the user you want to edit",
    required=True,
)
def edit_user(user_id: int) -> None:
    """
    Edits user by id
    """
    try:
        data = {"id": user_id}
        token = session_checker.get_token()
        response = requests.post(
            url="http://127.0.0.1:5000/edit_user",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
            json=data,
        )

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadIDException

        click.echo("User successfully edited...")

    except BadIDException as e:
        print(e)

    session_checker.save_last_interaction()


@admin.command()
@click.option("i", "--wid", help="Worker ID you want to edit.", type=str, required=True)
def edit_worker(wid: str) -> None:
    """
    Node configuration by worker id
    """
    session_checker.save_last_interaction()
    pass
    # worker_to_be_deleted = get_worker_by_id(wid)
    # MasterNode.terminate_worker(worker_to_be_deleted)


# def get_worker(wid: str) -> Worker:
#     return MasterNode.list_of_workers.get(wid)
