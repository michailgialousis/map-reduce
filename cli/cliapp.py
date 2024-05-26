from dataclasses import dataclass

import click
import json


class Config(object):
    def __init__(self):
        self.user_logged = False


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
@click.option('-a', is_flag=True, default=False)
@pass_config
def login(config, name: str, passw: str, a: bool) -> None:
    """
    User authentication with given credentials
    """

    # Get a user token all other services in the system will use this token.
    # New users shall be created by the Authentication Service and will have a unique username.

    if a:
        click.echo(f"Admin -> Name: {name} | Password: {passw}")
    else:
        click.echo(f"User -> Name: {name} | Password: {passw}")

    check_login(name, passw)


def check_login(name: str, passw: str) -> None:
    if name == 'user' and passw == '1234':
        click.echo("Login Successful.")
        import random
        token = str("".join([str(random.randint(1, 10)) for i in range(10)]))
        print(token)
        filename = "secret_token.txt"
        click.echo(token, file=open(filename, "w"))  # store generated token
        with open("good_tokens.txt", "a") as f:
            f.write("\n" + token)
    else:
        click.echo("Login Failed.")


@cli.group()
@pass_config
def jobs(config) -> None:
    """
    Job management commands
    """
    pass


@jobs.command()
@click.option('-i', type=click.File('r'), default='-', help='The input file for the map/reduce functions for the job.',
              required=True)
@click.option('-o', type=click.File('w'), default='-', help='The output file for the result of the job to be stored.',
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
@pass_config
def admin(config) -> None:
    """
    System administration
    """
    pass


@admin.command()
@click.option('--name', prompt='Username', help='The name of the user', required=True)
@click.option('--passw', prompt='Password', hide_input=True, help='The password of the user', required=True)
@click.option('-a', is_flag=True, default=False)
def create_user(name: str, passw: str, a: bool) -> User:
    """
    Creates user
    """
    is_admin = True
    new_user = None
    if check_token() and is_admin:  # check if the current user has a token and that they have administrator rights
        new_user = User(len(user_list), name, passw, "Admin") if a else User(len(user_list), name, passw, "User")

    user_list.append(new_user)

    return new_user


@admin.command()
@click.argument('uid', default=-1, type=int, required=True)
def delete_user(uid: int) -> None:
    """
    Deletes user with specified user id
    """
    click.echo(f"Deleting user with ID: {uid}")
    pass


@admin.command()
def show_users() -> None:
    """
    Shows all users
    """
    for current_user in user_list:
        click.echo(current_user)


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
