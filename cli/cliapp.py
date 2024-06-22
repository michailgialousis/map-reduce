from dataclasses import dataclass
from dotenv import load_dotenv
# import exceptions
# from custom_exceptions.exceptions import BadCredentialsException, CredentialExistsException, BadIDException
import requests
import click
import json
import os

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
@pass_config
def run(config, i: click.File, o: click.File) -> None:
    """
    [-i=<*.pickle>] : input file for map-reduce functions\n
    [-o=<output_file.>] : output file for the result
    """

    if check_token():  # check token with API
        click.echo(f"Token authentication successful\nInput File: {i}\nOutput File: {o}")
    else:
        click.echo(f"User has not been authenticated yet.\nPlease generate token with the login command.")


def check_token() -> bool:
    try:
        with open("secret_token.txt", "r") as f:
            token = str(f.read().strip())
        with open("good_tokens.txt", "r") as f:
            good_tokens = [str(line.strip()) for line in f.readlines()]
    except FileNotFoundError:
        token = ""
        good_tokens = []

    return token in good_tokens


@jobs.command()
@click.option('--jid', help="Job ID for the job you want information displayed.", type=int, required=False)
def show(jid: int) -> None:
    """
    [--jid=<job_id>] : Shows one current running jobs with job id = <job_id>
    """
    if check_token():
        try:
            click.echo(f"Job with ID: {jid} -> {jobs[jid]}")
        except TypeError:
            click.echo(f"Error with supplied ID: {jid}")
        except IndexError:
            click.echo(f"Job with ID {jid} does not exist.")
    else:
        click.echo(f"User has not been authenticated yet.\nPlease generate token with the login command.")


@jobs.command()
def show_all() -> None:
    """
    Show all current running jobs
    """
    if check_token():
        show_jobs()
    else:
        click.echo(f"User has not been authenticated yet.\nPlease generate token with the login command.")


@dataclass
class Job:
    id: int
    name: str
    status: str


@dataclass
class User:
    id: int
    name: str
    password: str
    type: str


def show_jobs():
    for current_job in jobs:
        click.echo(current_job)


jobs = [Job(i, str(f"Job_{i}"), "Alive") for i in range(5)]
jobs.extend([Job(i, str(f"Job_{i}"), "Dead") for i in range(5, 8)])
user_list = [User(i, f"User_{i}", str(1) * (i + 1), "User") for i in range(5)]
user_list.append(User(5, f"Admin_User", "1234", "Admin"))


@cli.group()
# @click.option('-c', prompt='Username', help='Calls the create-user function')
# @click.option('-d', prompt='Username', help='Calls the delete-user function')
# @click.option('-p', prompt='Username', help='Calls the show-users function')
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
def edit_nodes() -> None:
    """
    Node configuration
    """
    click.echo("Show all nodes")
    pass


def read_json_file(filename: str):
    with open(filename, 'r') as file:
        data = json.load(file)
    return data


def get_users(data: dict):
    return data.get('users', [])
