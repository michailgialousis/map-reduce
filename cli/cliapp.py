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
    User authentication with given credentials ([-a] flag for admin login)
    """

    # Get a user token all other services in the
    # system will use this token. New users shall be created by the Authentication
    # Service and will have a unique username.

    if a:
        click.echo(f"Admin -> Name: {name} | Password: {passw}")
    else:
        click.echo(f"User -> Name: {name} | Password: {passw}")

    check_login(name, passw)


def check_login(name: str, passw: str) -> None:
    # json_data = read_json_file("user_data.json")
    # users = get_users(json_data)
    # print(users)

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
    Job management commands (running, printing job info)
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


def show_jobs():
    for current_job in jobs:
        click.echo(current_job)


jobs = [Job(i, str(f"Job_{i}"), "Alive") for i in range(5)]
jobs.extend([Job(i, str(f"Job_{i}"), "Dead") for i in range(5, 8)])


@cli.group()
@pass_config
def admin(config) -> None:
    """
    administer the system (create and
    delete users, configure nodes, etc).
    """
    pass


@admin.command()
def create_user() -> None:
    """
    creates user
    """
    pass


@admin.command()
def delete_user() -> None:
    """
    deletes user
    """
    pass


@admin.command()
def edit_nodes() -> None:
    """
    Node configuration
    """
    pass


def read_json_file(filename: str):
    with open(filename, 'r') as file:
        data = json.load(file)
    return data


def get_users(data: dict):
    return data.get('users', [])
