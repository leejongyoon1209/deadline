# 사용자 외부 설정과 실제 배포 증빙 절차

아래는 준비한 명령과 절차이며 에이전트가 실행한 원격 작업이 아니다. 원격 저장소 생성·push·PR 병합·원격 배포·계정 설정은 별도 승인 전까지 수행하지 않는다. 기능 확장 없이 남은 평가 증거만 채운다.

## 1. ChatKHU 키와 실제 model

확인한 프로세스/User/Machine 환경 변수와 프로젝트·HW3 .env에 사용 가능한 설정이 없었다. 실제 API 호출은 미실시다. 공개 계약은 다음과 같다.

- Base URL: https://factchat-cloud.mindlogic.ai/v1/gateway
- 인증: Authorization Bearer
- 텍스트 model 조회: GET /models/?type=llm, 반환된 id 사용
- 생성: OpenAI 호환 Chat Completions. 학교 조직·계정의 모델 접근 권한은 실제 조회로 확인해야 한다.

공식 근거: [개요](https://docs.mindlogic.ai/docs/khu/api-gateway/getting-started/overview), [인증](https://docs.mindlogic.ai/docs/general/api-gateway/getting-started/authentication), [모델 목록](https://docs.mindlogic.ai/docs/general/api-gateway/getting-started/models).

사용자가 PowerShell에서 직접 설정한다. 키를 명령 문자열·채팅·파일에 붙여 넣지 않도록 숨김 입력을 사용한다.

```powershell
$secureKey = Read-Host 'ChatKHU API Key' -AsSecureString
$env:FACTCHAT_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password
$env:CHATKHU_BASE_URL = 'https://factchat-cloud.mindlogic.ai/v1/gateway'
$modelResponse = Invoke-RestMethod -Uri "$env:CHATKHU_BASE_URL/models/?type=llm" -Headers @{Authorization="Bearer $env:FACTCHAT_API_KEY"}
$modelResponse.data | Select-Object id
$env:CHATKHU_MODEL = Read-Host '반환 목록에서 확인한 텍스트 model id'
$env:DATABASE_PATH = 'data/llm-live-check.sqlite3'
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 18862
```

모델 목록 요청이 거부되면 학교 계정·조직 권한을 확인한다. 실제 반환 구조와 id를 확인하고 예시 모델명을 임의로 넣지 않는다. 키·헤더·전체 인증 오류 응답을 캡처하지 않는다.

18862 화면에서 3건 이상의 비민감 공지를 분석하고 원문·근거·추출·미확정 항목·통계 전후 차이를 기록한다. docs/evidence/fallback-docker.json의 세 예시는 현재 Fallback 검증 결과이며 실제 LLM 결과로 바꾸어 적지 않는다. 실제 호출에서 결함을 확인하면 그 응답의 안전한 fixture로 RED/test commit 후 수정·GREEN/fix commit을 한다.

## 2. GitHub 저장소와 PR

현재 origin 미설정이며 GitHub CLI는 PATH에서 발견하지 못했다. 먼저 사용자가 GitHub에서 빈 저장소를 만들거나 생성 작업을 승인해야 한다. 기존 로컬 main과 feature 이력을 유지한다. 원격에 README를 별도로 초기화하거나 force push하지 않는다.

승인 후 사용자가 실행할 준비 명령:

```powershell
git status --short --branch
$repoUrl = Read-Host '생성한 빈 GitHub 저장소 URL'
git remote add origin $repoUrl
git push -u origin main
git push -u origin feat/assignment-validation
```

GitHub 웹에서 main을 base, feat/assignment-validation을 compare로 PR을 만든다. 본문은 docs/pull-request.md를 사용한다. gh가 설치·인증된 환경에서는 다음 명령도 가능하다.

```powershell
gh pr create --base main --head feat/assignment-validation --title 'feat: build DEADLINE assignment management MVP' --body-file docs/pull-request.md
```

필수 test 체크를 확인하고 검토·별도 승인 뒤 main에 병합한다. 실제 Repository/병합 PR URL은 아직 없으므로 제출 문서에서 미완료다.

## 3. Docker Hub와 GitHub 설정 이름

Repository Settings → Secrets and variables → Actions에서 사용자가 직접 설정한다.

| 종류 | 이름 | 용도 |
|---|---|---|
| Variable | DOCKERHUB_IMAGE | 계정/저장소, 태그 제외 |
| Variable | DOCKERHUB_USERNAME | Docker Hub 사용자 |
| Secret | DOCKERHUB_TOKEN | 이미지 push 인증 |
| Secret | FACTCHAT_API_KEY | deploy에서만 주입 |
| Variable | CHATKHU_BASE_URL | 확인한 공개 base URL |
| Variable | CHATKHU_MODEL | 사용자 계정에서 확인한 텍스트 model id |

현재 Docker credential helper와 Docker Hub auth 항목의 존재만 확인했다. 실제 계정·토큰 유효성 및 GitHub Secrets는 확인하지 않았다. private 이미지면 배포 Runner의 pull 인증도 별도로 필요하다.

## 4. Runner와 기존 HW3 격리

HW3 .runner는 Spam-Detection-Web-App 저장소에 등록되어 있다. 로컬 actions.runner 서비스와 Listener/Worker 프로세스는 조회되지 않았다. GitHub 서버의 online 상태는 미확인이다. 이 Runner를 DEADLINE에 사용 가능하다고 가정하거나 재등록하지 않았다.

새 저장소 Settings → Actions → Runners에서 Windows/X64용 별도 Runner를 별도 디렉터리에 구성하거나, 조직 공유 Runner 권한을 확인한다. 기존 HW3 Runner를 덮어쓰거나 중단하지 않는다. workflow의 라벨은 self-hosted, Windows, X64이고 GitHub Environment는 personal-hw6다.

personal-hw6는 기존 HW3와 분리된 DEADLINE 전용 검증 환경으로 만든다. 기본 배포 컨테이너 deadline-hw6와 Volume deadline-hw6-data는 HW3 이름을 사용하지 않는다. 8000 포트 충돌을 먼저 확인한다. 이번 로컬 검증 리소스는 별도의 고유 이름·18860/18861로 분리했다.

## 5. 실제 test 실패에 따른 배포 차단·성공 화면

`.github/workflows/deploy.yml`의 같은 test→build→deploy gate를 사용한다. 아직 원격 실행하지 않았다.

1. DEADLINE 전용 격리 환경에서 main 정상 실행을 먼저 확보한다. test/build/deploy와 /health의 DB·SHA를 확인하고 run URL·화면을 저장한다.
2. 같은 workflow를 main에서 workflow_dispatch로 실행하되 gate_failure=true로 설정한다. 실패 테스트는 해당 실행의 RUNNER_TEMP에만 생성되므로 최종 브랜치에는 남지 않는다.
3. test의 실제 assertion 실패와 build/deploy skipped를 확인한다. main/event 조건은 참이고 gate_failure를 두 job의 if에 사용하지 않는다. 따라서 branch 제한만으로 skip된 화면과 구분한다.
4. gate_failure=false로 같은 main·같은 jobs·같은 DEADLINE 전용 대상에서 정상 실행을 확인한다. 임시 실패 파일은 다음 새 Runner 실행에 수집되지 않는다.
5. 실패·성공의 workflow 파일과 SHA를 대조하고 기존 정상 서비스가 실패 실행에서 교체되지 않았음을 확인한다.

테스트 실패를 성공으로 감싸거나 continue-on-error/always로 배포 gate를 우회하지 않는다. 로컬 Docker 정상·롤백 성공을 실제 Actions 실패/성공 화면으로 대체하지 않는다.
