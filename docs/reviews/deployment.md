# 배포 안정성 서브에이전트 리뷰

기준 SHA: `60ae24042ae7a61fbcd9b126bc6ee80de6be2481`.

AGENTS.md, app/deployment.py, Dockerfile, compose.yaml, 실제 배포 workflow와 배포 테스트를 확인했다. 실제 Docker·운영 서버·네트워크·커밋은 실행하지 않았다. 아래 두 발견은 Docker 명령·Health 함수를 주입한 로컬 Python 실행으로 확인했다. 구현은 수정하지 않았다.

## 1. P1 — inspect 오류를 부재로 처리해 기존 컨테이너를 강제 삭제할 수 있음

- 위치: `app/deployment.py:15`~`18`, `49`~`53`.
- 확인 상태: 주입 재현 확인. 실제 Docker에서 서비스 삭제를 실행한 것은 아님.
- 시나리오: 이미지 pull 성공 뒤 기존 `deadline-hw6`의 inspect가 일시 오류로 실패한다. 컨테이너는 여전히 존재하므로 신규 run은 이름 충돌로 실패한다.
- 기대: 기존 컨테이너 존재 여부를 확인할 수 없으면 배포를 중단하고 기존 컨테이너를 건드리지 않는다.
- 실제: inspect의 모든 RuntimeError를 `old_commit=None`으로 바꾼다. 이어 run 실패의 정리 경로가 `docker rm -f deadline-hw6`를 호출한다. 기존 컨테이너가 삭제될 수 있다. 최종 오류의 “기존 버전은 변경되지 않았습니다” 문구도 해당 경로에서는 사실이 아니다. Volume 삭제는 재현되지 않았으며 데이터 손실을 주장하지 않는다.
- 수정안: 컨테이너 목록 조회로 부재를 성공적으로 확인한 경우만 최초 배포로 처리하거나, Docker 오류형을 나누어 not-found만 구분한다. 조회 자체의 오류는 즉시 중단한다. 정리도 이번 배포에서 새 컨테이너 생성을 시도·확인한 경우로 한정한다.
- 회귀 테스트: inspect/list 오류를 주입하고 `run`, `stop`, `rm -f`가 실행되지 않는지 검증한다. 실제 RED를 먼저 커밋한 후 수정한다.

실제 재현한 최소 코드:

```python
from app.deployment import deploy

commands = []
def run(args):
    commands.append(args)
    if args[0] == 'inspect':
        raise RuntimeError('temporary inspect error')
    if args[0] == 'run':
        raise RuntimeError('container name already in use')
    return ''

try:
    deploy('repo/image:new', 'new-commit', run, lambda url, commit: True)
except RuntimeError:
    pass
print(['rm', '-f', 'deadline-hw6'] in commands)
```

실제 출력: `True`.

## 2. P2 — Health의 SHA가 이미지가 아니라 배포 인수로 덮어써짐

- 위치: `app/deployment.py:38`~`45`, Dockerfile `3`~`4`; app/main.py의 DEPLOYED_COMMIT 환경 변수 읽기와 Health 응답.
- 확인 상태: 코드 확인 및 주입 재현 확인. 실제 오래된 이미지의 기동은 미실시.
- 시나리오: 잘못 지정한 태그 또는 덮어쓴 태그가 이전 코드 이미지인데 요청 commit은 새 SHA다. 배포 함수는 새 이미지의 `org.opencontainers.image.revision`을 확인하지 않는다.
- 기대: pull한 이미지의 빌드 revision이 배포 대상 SHA와 일치하는지 확인한 뒤 기존 버전을 중단한다.
- 실제: `docker run -e DEPLOYED_COMMIT=new-commit`과 container label을 요청값으로 만든다. 서비스 Health는 이 환경 값을 그대로 반환하므로 이전 코드 이미지도 새 commit처럼 보고할 수 있다. fake에서 이미지의 빌드 revision을 `old-commit`으로 두고 Health가 실행 env를 보고하도록 했을 때 `status: ok`, `commit: new-commit`으로 종료됐다. 새 이미지 revision 조회 명령은 없었다.
- 수정안: pull 후 `docker image inspect`로 이미지의 빌드 revision label을 읽어 요청 commit과 일치하는지 확인한다. 가능하면 workflow에서 push 결과 digest를 전달해 immutable 이미지로 배포한다. 최소 MVP 수정은 revision 불일치 시 기존 컨테이너 중단 전에 실패하는 것이다.
- 회귀 테스트: 이미지 revision이 old, 요청이 new인 fake를 두고 배포 실패 및 기존 컨테이너 무변경을 검증한다.

실제 재현의 핵심:

```python
class StaleImage:
    def __init__(self):
        self.commands = []
        self.built_commit = 'old-commit'
        self.reported = None
    def __call__(self, args):
        self.commands.append(args)
        if args[0] == 'inspect':
            raise RuntimeError('current container not found')
        if args[0] == 'run':
            self.reported = next(x.split('=', 1)[1]
                                 for x in args if x.startswith('DEPLOYED_COMMIT='))
        return ''
    def health(self, url, commit):
        return self.reported == commit

fake = StaleImage()
print(deploy('repo/image:stale', 'new-commit', fake, fake.health))
```

실제 반환: `{'status': 'ok', 'commit': 'new-commit', 'image': 'repo/image:stale'}`.

## 확인한 설정과 미확인 사항

- 설정 수준 확인: build는 test, deploy는 build의 needs에 의존한다. 해당 두 job에 always나 gate_failure 자체를 이용한 skip 조건은 없다. main의 workflow_dispatch 실패 증명 경로가 존재한다.
- 설정 수준 확인: PR test는 GitHub-hosted이고 실제 배포는 신뢰한 main의 Windows Self-hosted 경로다. API 키는 deploy에서만 전달한다.
- 설정 수준 확인: Compose 호스트 게시 주소는 127.0.0.1이고 이름 있는 Volume을 사용한다. 배포 제어에 Volume 삭제 명령은 없다. 기존 컨테이너 보존을 통한 정상 Health 실패 복구 경로는 주입 테스트로 구현되어 있다.
- 미확인: 실제 CI 차단·성공 화면, Docker 이미지 build/start, Volume UID 쓰기 권한, 재배포 데이터 유지, Runner 온라인 상태, 실제 Health 및 rollback. 설정·Mock의 성공을 이 실행 증거로 대체하지 않는다.
- 추가 범위: 오래된 이미지의 revision 검증과 inspect 오류 처리의 두 실질 결함만 채택 대상으로 제안한다. 고급 배포 방식·무중단 배포·다중 서버는 권고하지 않는다.

## 수정 후 재검토

재검토 기준 SHA: `109415b1c477d67c4db58d72155b415b0e4a1d72`.
회귀 테스트 커밋: `6289386` (`test: reproduce reviewed correctness and rollout defects`).

기존 두 발견만 다시 확인했다. 실제 Docker·네트워크·운영 변경·pytest 실행·구현 또는 테스트 수정·커밋은 하지 않았다. 아래 수치는 새 테스트를 작성한 결과가 아니라, 주입 fake를 직접 호출한 재현 결과다. 전체 82건 통과는 부모 에이전트의 실행 결과이며 이 재리뷰에서 재실행한 것으로 주장하지 않는다.

### P1 해결 확인 — 조회 오류 시 파괴적 명령 없이 중단

수정 위치: `app/deployment.py:18`~`23`.

- 컨테이너 목록 조회가 성공한 뒤 정확한 이름의 존재를 확인한다.
- 목록 조회 또는 기존 컨테이너 inspect의 RuntimeError가 최초 배포로 바뀌지 않고 즉시 전파된다.
- 재현 A: 이미지 revision은 요청 SHA와 일치하고 ps가 기존 이름을 반환한 뒤 inspect에 일시 오류를 주입했다. 실제 결과는 `temporary inspect error`, `run/stop/rm/rename/start` 호출 0건이었다.
- 재현 B: ps에 일시 오류를 주입했다. 실제 결과는 `temporary list error`, 동일한 파괴적 명령 0건이었다.
- 판정: 최초 발견 경로에서 기존 컨테이너를 rm -f하는 문제는 해결됐다. 실제 엔진 장애에서의 동작은 여전히 미확인이다.

### P2 해결 확인 — 이미지 revision 불일치 시 기존 버전 변경 전에 중단

수정 위치: `app/deployment.py:15`~`17`.

- pull 직후 이미지의 `org.opencontainers.image.revision`을 읽어 요청 commit과 비교한다.
- 이미지 label이 `old-commit`, 요청이 `new-commit`인 fake로 직접 재현했다.
- 실제 오류는 `이미지의 실제 빌드 SHA가 배포 대상과 다릅니다.`였다.
- 호출은 `pull`, `image inspect`뿐이었고 기존 컨테이너 조회·중단·신규 run·강제 삭제는 없었다.
- 판정: 오래된 이미지가 주입된 Health SHA만으로 성공하는 최초 발견 경로는 해결됐다. 실제 Docker의 label 값과 이미지 기동은 미검증이다.

검토 결과 기존 두 지적은 로컬 주입 재현 범위에서 모두 해결됐다. 실제 CI 배포 차단·Volume 유지·Health/rollback 증거의 미확인 상태는 그대로다.
