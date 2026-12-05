"""개인용 Docker 배포. 기존 컨테이너를 보존해 이미지·환경을 함께 복구한다."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import urllib.request

def deploy(image, commit, run, health, wait=lambda: None, env_file=None, port=8000, name='deadline-hw6', volume='deadline-hw6-data'):
    base = f'http://127.0.0.1:{port}/health'
    previous = name + '-previous'
    run(['pull', image])
    revision = run(['image', 'inspect', '--format', '{{index .Config.Labels "org.opencontainers.image.revision"}}', image]).strip()
    if revision != commit:
        raise RuntimeError('이미지의 실제 빌드 SHA가 배포 대상과 다릅니다.')
    existing = run(['ps', '-a', '--format', '{{.Names}}', '--filter', f'name=^/{name}$']).splitlines()
    if name in existing:
        old_commit = run(['inspect', '--format', '{{index .Config.Labels "deadline.commit"}}', name]).strip()
        if not old_commit or old_commit == '<no value>':
            raise RuntimeError('기존 컨테이너의 소유 라벨을 확인할 수 없습니다.')
    else:
        old_commit = None
    if old_commit and (old_commit == '<no value>' or not health(base, old_commit)):
        raise RuntimeError('이전 컨테이너의 정상 상태·소유 라벨을 확인할 수 없습니다.')
    backed_up = stopped = False
    def ready(expected):
        for _ in range(15):
            if health(base, expected):
                return True
            wait()
        return False
    try:
        if old_commit:
            try:
                run(['rm', previous])
            except RuntimeError:
                pass
            run(['stop', name])
            stopped = True
            run(['rename', name, previous])
            backed_up = True
        args = ['run', '-d', '--name', name, '--restart', 'unless-stopped',
                '--label', f'deadline.commit={commit}', '-p', f'127.0.0.1:{port}:8000',
                '-v', f'{volume}:/data', '-e', 'DATABASE_PATH=/data/deadline.sqlite3',
                '-e', f'DEPLOYED_COMMIT={commit}']
        if env_file:
            args += ['--env-file', str(env_file)]
        run([*args, image])
        if not ready(commit):
            raise RuntimeError('새 버전 Health/SHA 확인 실패')
        return {'status': 'ok', 'commit': commit, 'image': image}
    except Exception as exc:
        if backed_up or old_commit is None:
            try:
                run(['rm', '-f', name])
            except RuntimeError:
                pass
        if backed_up:
            run(['rename', previous, name])
        if stopped:
            run(['start', name])
            if not ready(old_commit):
                raise RuntimeError('배포 실패 및 이전 버전 복구 확인 실패') from exc
            raise RuntimeError('배포 실패, 이전 정상 버전으로 복구했습니다.') from exc
        raise RuntimeError('배포 실패. 복구할 이전 정상 버전이 없거나 기존 버전은 변경되지 않았습니다.') from exc

def docker(args):
    result = subprocess.run(['docker', *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f'Docker {args[0]} 실패')
    return result.stdout

def check_health(url, commit):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=3) as response:
            data = json.load(response)
        return data.get('status') == 'ok' and data.get('database') == 'ok' and data.get('commit') == commit
    except Exception:
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', required=True)
    parser.add_argument('--commit', required=True)
    args = parser.parse_args()
    lock = Path(tempfile.gettempdir()) / 'deadline-hw6-deploy.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    env_path = None
    try:
        os.close(fd)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=False) as env:
            env_path = Path(env.name)
            for key in ('FACTCHAT_API_KEY', 'CHATKHU_BASE_URL', 'CHATKHU_MODEL'):
                value = os.getenv(key, '')
                if '\n' in value or '\r' in value:
                    raise ValueError('연결 설정에 줄바꿈은 허용하지 않습니다.')
                env.write(f'{key}={value}\n')
        os.chmod(env_path, 0o600)
        if os.name == 'nt':
            import getpass
            subprocess.run(['icacls', str(env_path), '/inheritance:r', '/grant:r', f'{getpass.getuser()}:(F)'], check=True, capture_output=True)
        result = deploy(args.image, args.commit, docker, check_health, lambda: time.sleep(2), env_path)
        print(json.dumps(result))
    finally:
        if env_path is not None:
            env_path.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)

if __name__ == '__main__':
    main()
