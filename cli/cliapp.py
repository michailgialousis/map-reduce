from dataclasses import dataclass
from dotenv import load_dotenv
import requests
import click
import os
import etcd3

client = etcd3.client()

if os.path.isfile(".env"):
    # print(f"The file exists.")
    # Load environment variables from .env file
    load_dotenv()

    # Retrieve the token
    token = os.getenv('MY_TOKEN')
    # click.echo(f"Token : {token}")
else:
    # print(".env file does not exist.")
    token = ""


class BadCredentialsException(Exception):
    """Exception raised for invalid credentials"""

    def __str__(self):
        return "BadCredentialsException: Invalid credentials"


class CredentialExistsException(Exception):
    """Exception raised for credentials already existing"""

    def __str__(self):
        return "CredentialExistsException: Invalid credentials"


class BadIDException(Exception):
    """Exception raised for bad id given """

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


@cli.command()
@click.option('--name', prompt='Username', help='The name of the user', required=True)
@click.option('--passw', prompt='Password', hide_input=True, help='The password of the user', required=True)
@pass_config
def login(config, name: str, passw: str) -> None:
    """
    User authentication with given credentials
    """

    # Get a user token all other services in the system will use this token.
    # New users shall be created by the Authentication Service and will have a unique username.

    try:
        data = {"username": name,
                "password": passw}

        response = requests.post(url="http://127.0.0.1:5000/login", headers={"Content-Type": "application/json"},
                                 json=data)

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadCredentialsException

        click.echo(f"Username: {name} - Password: {passw} - Token: {response.json()['token']}")
        click.echo("User successfully logged in...")

        with open('.env', 'w') as f:
            f.write(f'MY_TOKEN={response.json()['token']}')

    except BadCredentialsException as e:
        print(e)


@cli.group()
@pass_config
def jobs(config) -> None:
    """
    Job management commands
    """
    pass


@jobs.command()
@click.option('--input', '-i', type=click.File('r'), default='-',
              help='The input file for the map/reduce functions for the job.',
              required=True)
@click.option('--output', '-o', type=click.File('w'), default='-',
              help='The output file for the result of the job to be stored.',
              required=True)
@click.option('-M', type=int, default='-',
              help='The amount of workers to spin up for map job.',
              required=True)
@click.option('-R', type=int, default='-',
              help='The amount of workers to spin up for reduce job.',
              required=True)
@click.option('-w', '--wamount', type=int, default=10, help='The amount of workers to be run for this job.')
@pass_config
def run(config, i: click.File, o: click.File) -> None:
    """
    [-i=<*.pickle>] : input file for map-reduce functions\n
    [-o=<output_file.>] : output file for the result\n
    [-w=<worker_amount>] : amount of workers to be spun up
    """


@jobs.command()
@click.option('--jid', help="Job ID for the job you want information displayed.", type=str, required=False)
def show(jid: str) -> None:
    """
    [--jid=<job_id>] : Shows one current running jobs with job id = <job_id>
    """
    # job = get_job_by_id(jid)
    # worker_ids = job.worker_ids

    worker_amount = int(client.get(f"{jid}/workers/len/")[0])
    status = client.get(f"{jid}/status/")[0].decode("utf-8")
    click.echo("JOB ID | WORKER AMOUNT |  STATUS ")
    click.echo(f"{jid: >6} | {worker_amount: >13} | {status: >8}")
    click.echo("Workers:\n---------------------------------------------")
    for i in range(worker_amount):
        worker_name = f"worker_100{i}"
        key_value_amount = int(client.get(f"{jid}/{worker_name}/keys/len/")[0].decode("utf-8"))
        status = client.get(f"{jid}/{worker_name}/status/")[0].decode("utf-8")
        worker_type = client.get(f"{jid}/{worker_name}/type/")[0].decode("utf-8")

        click.echo(
            f"Worker : {worker_name} - <key,value> amount : {key_value_amount} - status : {status} - type : {worker_type}")
        for j in range(key_value_amount):
            key = client.get(f"{jid}/{worker_name}/{f"key_{j}"}/")[0].decode("utf-8")
            value = client.get(f"{jid}/{worker_name}/{f"value_{j}"}/")[0].decode("utf-8")

            click.echo(f"key : {key} | value : {value}")
        click.echo("---------------------------------------------")


@jobs.command()
def show_all() -> None:
    """
    Show all current running jobs
    """
    job_ids = get_job_ids()

    click.echo("JOB ID | WORKER AMOUNT |  STATUS ")
    click.echo("-" * 36)
    for job_id in job_ids:
        worker_amount = int(client.get(f"{job_id}/workers/len/")[0])

        status = client.get(f"{job_id}/status/")[0].decode("utf-8")

        click.echo(f"{job_id: >6} | {worker_amount: >13} | {status: >8}")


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
@click.option('--name', prompt='Username', help='The name of the user', required=True)
@click.option('--email', prompt='Email', help='The email of the user', required=True)
@click.option('--passw', prompt='Password', hide_input=True, help='The password of the user', required=True)
@click.option('-a', is_flag=True, default=False)
@pass_config
def create_user(config, name: str, email: str, passw: str, a: bool) -> None:
    """
    Creates user
    """
    role = 'admin' if a else 'plain'

    try:
        data = {"username": name,
                "email": email,
                "password": passw,
                "role": role}

        response = requests.post(url="http://127.0.0.1:5000/register",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
                                 json=data)

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadCredentialsException

        click.echo(f"{role.capitalize()} User successfully created...")
        click.echo(f"Username: {name} - Password: {passw} - Role: {role}")

    except CredentialExistsException as e:
        click.echo("Username and/or Email already exists...")


@admin.command()
@click.option('--user_id', '--id', prompt='ID', type=int, help='The id of the user you want to edit', required=True)
def delete_user(user_id: int) -> None:
    """
    Deletes user with specified user id
    """
    try:
        data = {"id": user_id}

        response = requests.delete(url="http://127.0.0.1:5000/delete_user",
                                   headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
                                   json=data)

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadIDException

        click.echo("User successfully deleted...")

    except BadIDException as e:
        print(e)


# client.get(f"{worker_id}/status")


@admin.command()
def show_users() -> None:
    """
    Shows all users
    """
    try:
        response = requests.get("http://127.0.0.1:5000/users", headers={"Authorization": f"Bearer {token}"})

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadCredentialsException

        click.echo("ID    |  Name                |  Email               | Role          "
                   "\n---------------------------------------------------------")

        for user in response.json():
            click.echo(f"{user['id'] : 5} | {user['username'] : <20} | {user['email'] : <20} | {user['role'] : <10}")
    except BadCredentialsException as e:
        print(e)


@admin.command()
@click.option('--user_id', '--id', prompt='ID', type=int, help='The id of the user you want to edit', required=True)
def edit_user(user_id: int) -> None:
    """
    Edits user by id
    """
    try:
        data = {"id": user_id}

        response = requests.post(url="http://127.0.0.1:5000/edit_user",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
                                 json=data)

        click.echo(response.status_code)

        if response.status_code != 200:
            raise BadIDException

        click.echo("User successfully edited...")

    except BadIDException as e:
        print(e)


@admin.command()
@click.option('i', '--wid', help="Worker ID you want to edit.", type=str, required=True)
def edit_worker(wid: str) -> None:
    """
    Node configuration by worker id
    """
    pass
    # worker_to_be_deleted = get_worker_by_id(wid)
    # MasterNode.terminate_worker(worker_to_be_deleted)

# def get_worker(wid: str) -> Worker:
#     return MasterNode.list_of_workers.get(wid)
