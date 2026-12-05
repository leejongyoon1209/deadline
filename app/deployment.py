"""Docker 배포 제어 계약. 외부 명령과 Health를 주입해 검사한다."""

def deploy(image, commit, run, health, wait=lambda: None, env_file=None, port=8000, name='deadline-hw6', volume='deadline-hw6-data'):
    raise NotImplementedError
