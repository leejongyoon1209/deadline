"""실제 Docker·네트워크 없이 명령 주입으로 배포/복구를 검사한다."""
import pytest
from app.deployment import deploy

class DockerFake:
    def __init__(self, existing=True, pull_error=False):
        self.commands = []
        self.existing = existing
        self.pull_error = pull_error
    def __call__(self, args):
        self.commands.append(args)
        if args[:2] == ['image', 'inspect']:
            return 'new-commit'
        if args[0] == 'ps':
            return 'deadline-hw6' if self.existing else ''
        if args[0] == 'pull' and self.pull_error:
            raise RuntimeError('pull failed')
        if args[0] == 'inspect':
            if not self.existing:
                raise RuntimeError('not found')
            return 'old-commit'
        return ''

def test_success_uses_loopback_volume_and_expected_health():
    docker = DockerFake()
    result = deploy('repo/image:new', 'new-commit', docker, lambda url, commit: True)
    start = next(c for c in docker.commands if c[0] == 'run')
    assert '127.0.0.1:8000:8000' in start and 'deadline-hw6-data:/data' in start
    assert result['commit'] == 'new-commit'
    assert not any(c[:2] == ['volume', 'rm'] for c in docker.commands)

def test_health_failure_restores_previous_container_and_commit():
    docker = DockerFake()
    health_calls = []
    def health(url, commit):
        health_calls.append(commit)
        return commit == 'old-commit'
    with pytest.raises(RuntimeError, match='복구'):
        deploy('repo/image:new', 'new-commit', docker, health)
    assert ['rename', 'deadline-hw6-previous', 'deadline-hw6'] in docker.commands
    assert ['start', 'deadline-hw6'] in docker.commands
    assert health_calls[-1] == 'old-commit'

def test_pull_failure_does_not_stop_existing_service():
    docker = DockerFake(pull_error=True)
    with pytest.raises(RuntimeError):
        deploy('repo/image:new', 'new-commit', docker, lambda url, commit: True)
    assert not any(c[0] == 'stop' for c in docker.commands)

def test_first_deployment_failure_has_no_fake_rollback_success():
    docker = DockerFake(existing=False)
    with pytest.raises(RuntimeError, match='이전'):
        deploy('repo/image:new', 'new-commit', docker, lambda url, commit: False)
    assert not any(c[0] == 'start' for c in docker.commands)
