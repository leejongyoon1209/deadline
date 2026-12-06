# Windows 배포 Python 설치 오류 대응

확인일: 2026-12-06, Asia/Seoul.

후속 확인: PR #2 병합 후 main `9ed7913`의 실제 [Actions #5](https://github.com/leejongyoon1209/deadline/actions/runs/47628875599)·[#7](https://github.com/leejongyoon1209/deadline/actions/runs/47630007832)에서 기존 Python/Docker 점검과 deploy가 성공했다. 아래의 원격 미확인 표시는 수정 당시의 기록이며, 최신 결과는 [최종 검증](final-verification.md)에 있다.

## 원인과 수정 범위

사용자 제공 실행 결과: [저장소](https://github.com/leejongyoon1209/deadline)의 PR #1 병합 후 main `eba5610`에서 test와 build는 성공했고 Self-hosted Runner도 연결됐지만, deploy의 setup-python이 Python 3.13.17을 설치하면서 레지스트리 PermissionDenied/SecurityException으로 실패했다. 원격 실행 로그를 이번 작업에서 직접 조회한 것은 아니다.

`git fetch origin main`으로 `eba5610`을 확인하고 그 커밋에서 `codex/fix-windows-deploy-python`을 생성했다. deploy의 setup-python을 제거하고 기존 Python 실행 파일을 검증한 뒤 `GITHUB_ENV`를 통해 다음 단계에 전달한다. `py` 런처나 PATH의 임의 Python을 호출하지 않는다.

기본 경로는 `%LOCALAPPDATA%\Programs\Python\Python313\python.exe`다. Runner 계정의 설치 경로가 다르면 GitHub Repository 또는 `personal-hw6` Environment의 **Variable** `DEPLOY_PYTHON_PATH`에 실제 실행 파일의 절대 경로를 설정한다. 경로 문자열에 따옴표를 넣지 않는다. Python은 새로 설치하지 않으며 기존 3.13인지 검사한다. 배포 모듈은 표준 라이브러리만 사용하므로 배포 호스트에 pip 설치 단계도 추가하지 않았다.

Windows 기본 `powershell`로 배포 단계를 실행한다. 현재 로컬 PATH의 pwsh는 Codex 번들에만 있었고 일반 설치 경로에는 없었다. Runner의 PATH에 그 번들이 존재한다고 가정하지 않는다. 사전 점검에서 pwsh의 존재는 알리지만 배포의 필수 조건으로 삼지 않는다.

GitHub-hosted test와 build job은 원격 main의 YAML과 구조적으로 동일하다. 기존 needs, main/event 조건, gate_failure, 이미지/SHA 확인, Health 실패 rollback, Secrets 전달 방식은 유지했다. 서비스 코드와 보고서는 변경하지 않았다.

## 실제 검증

| 항목 | 실제 결과 |
|---|---|
| RED | `.\.venv\Scripts\python.exe -m pytest tests/deployment/test_pipeline.py -q`: 1 passed, 1 failed, 2.21초. deploy에 setup-python이 남아 있다는 assertion으로 실패 |
| 테스트 커밋 | `248dbfe` — `test: prevent Python installation on Windows deploy runner` |
| GREEN | `.\.venv\Scripts\python.exe -m pytest -q`: **83 passed**, 실패·오류·skip 0, warning 1, 1.84초 |
| 수정 커밋 | `0249333` — `fix: reuse installed Python for Windows deployment` |
| Python | 위 기본 경로의 기존 Python **3.13.5**, 배포 모듈의 `--help` 실행 성공 |
| 런처 주의 | `py -0p`는 실패한 tool cache의 3.13.17 경로를 가리킴. 등록 정보는 수정하지 않음 |
| 셸 | Windows PowerShell **5.1.26100.9818**에서 워크플로의 사전 점검 스크립트를 그대로 실행, 종료 코드 0 |
| pwsh 없는 환경 | 현재 프로세스 PATH에서 번들 pwsh 경로만 제외하고 사전 점검 실행 성공 |
| 명시적 경로 | `DEPLOY_PYTHON_PATH`로 기존 실행 파일을 지정해 성공 |
| 잘못된 경로 | 존재하지 않는 실행 파일을 지정하면 종료 코드 1, Python 전달 파일을 쓰기 전에 중단 |
| Docker | 사전 점검에서 Client/Server **29.8.2**, context `desktop-linux` 접근 확인. version 조회만 실행 |
| 변경 제한 | 관리자 권한 부여·레지스트리 변경·Python 제거·Runner 설정 변경·Docker 리소스 변경 없음 |

일반 샌드박스에서 처음 실행한 전체 pytest는 6개 진행 후 응답이 멈췄다. 해당 실행의 Python 프로세스만 식별해 종료하고 샌드박스 밖에서 위 GREEN을 확인했다. 멈춘 실행은 성공으로 계산하지 않았다. warning은 기존 Starlette의 AnyIO BlockingPortal deprecated alias 관련 1건이다.

로컬 사용자 환경의 실행 확인이며 **실제 Runner 계정에서 수정 후 원격 배포가 성공한 것은 아직 미확인**이다. 원격 push, PR 생성, 병합, 배포 재실행은 수행하지 않았다.

## 사용자 실행 절차

```powershell
git switch codex/fix-windows-deploy-python
git push -u origin codex/fix-windows-deploy-python
```

[PR 비교 화면](https://github.com/leejongyoon1209/deadline/compare/main...codex%2Ffix-windows-deploy-python?expand=1)에서 base `main`, compare `codex/fix-windows-deploy-python`을 확인하고 Draft PR을 만든다. 제목 예: `fix: reuse installed Python for Windows deployment`. 본문에는 설치 단계 제거, 기존 Python 명시 호출, 83개 테스트 통과, 실제 원격 재배포 미확인을 적는다.

PR의 hosted test 통과를 확인한 뒤 사용자가 병합한다. main 배포에서 사전 점검의 Python 경로/버전과 Docker 접근, 최종 `/health`의 commit SHA를 확인한다. 이전 실패 실행만 재실행하면 이전 YAML을 사용하므로 **수정이 병합된 main의 새 실행**을 확인해야 한다.

기본 경로가 없다면 Runner를 실행하는 동일 계정에서 다음 명령으로 이미 설치된 실행 파일을 확인하고 `DEPLOY_PYTHON_PATH`를 설정한다. `py` 런처의 출력만으로 결정하지 않는다.

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -c 'import sys; print(sys.executable); print(sys.version)'
Get-Command powershell, pwsh, docker -ErrorAction SilentlyContinue
docker version
```

정상 main 배포 확인 후 같은 워크플로를 main에서 `gate_failure=true`로 실행해 test 실패에 따른 실제 build/deploy 차단을 기록하고, `false`의 정상 실행도 확보한다. 이 원격 검증은 아직 수행하지 않았다.

환경 변수 전달 방식은 [GitHub 공식 workflow commands 문서](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands#setting-an-environment-variable)를 따른다.
