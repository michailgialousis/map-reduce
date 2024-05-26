# test_cli.py
import pytest
from click.testing import CliRunner
from cliapp import cli, Config


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def config():
    return Config()


def test_login_success(runner, config):
    result = runner.invoke(cli, ['login', '--name', 'user', '--passw', '1234'])
    assert result.exit_code == 0
    assert "Login successful" in result.output


def test_login_failure(runner, config):
    result = runner.invoke(cli, ['login', '--name', 'wronguser', '--passw', 'wrongpass'])
    assert result.exit_code == 0
    assert "Login failed" in result.output


def test_job_run_without_login(runner, config):
    result = runner.invoke(cli, ['job', 'run', '-i', 'input.pickle'])
    assert result.exit_code != 0
    assert "User has not logged in yet" in result.output


def test_job_run_with_login(runner, config):
    runner.invoke(cli, ['login', '--name', 'user', '--passw', '1234'])
    result = runner.invoke(cli, ['job', 'run', '-i', 'input.pickle'])
    assert result.exit_code == 0
    assert "Reading input.pickle" in result.output


def test_display_jobs_without_login(runner, config):
    result = runner.invoke(cli, ['job', 'display'])
    assert result.exit_code != 0
    assert "User has not logged in yet" in result.output


def test_display_jobs_with_login(runner, config):
    runner.invoke(cli, ['login', '--name', 'user', '--passw', '1234'])
    result = runner.invoke(cli, ['job', 'display'])
    assert result.exit_code == 0
    assert "Job_0" in result.output
    assert "Job_4" in result.output
