# 배포 설정과 남은 실제 검증

## 현재 확인

Compose 구성 검사는 통과했다. Docker CLI 29.8.2 / Compose v5.5.1이 있지만 현재 desktop-linux Engine named pipe에 연결하지 못했다. 컨테이너 build·실행·Volume 재배포·실제 rollback은 미실시다. 주입 기반 rollout 테스트와 workflow 구조 검사는 실제 pytest로 수행했다. 이를 실제 배포 성공으로 제시하지 않는다.

HW3 후보는 `C:\Users\bidak\오픈소스 과제\오픈소스2\upload`다. Windows Self-hosted 설정·Runner 폴더·성공 CI 뒤 CD·Health/rollback 표현을 확인했다. 현재 온라인 상태·권한·새 저장소 사용 가능 여부는 미확인이다. 기존 서비스를 변경하거나 Runner를 재등록하지 않았다.

## 구성

- 컨테이너: deadline-hw6, Volume: deadline-hw6-data, DB: /data/deadline.sqlite3.
- 게시 주소: 127.0.0.1:8000. 원격 접속은 SSH 터널 또는 통제된 VPN만 사용한다.
- API 키는 실행 환경에서 주입한다. .env·키·DB는 빌드 문맥과 Git에서 제외한다.
- 이미지의 빌드 SHA label, 컨테이너 label, Health의 SHA를 확인한다.
- 기존 정상 컨테이너를 -previous로 보존해 실패 시 이미지와 환경을 함께 복구한다. Volume은 삭제하지 않는다.
- DB 스키마는 현재 v1이다. 구버전과 호환되지 않는 마이그레이션은 자동 rollback으로 처리하지 않는다.
- CLI는 로컬 배포 잠금을 사용하고 임시 비밀 파일을 정리한다. 강제 종료로 남은 lock은 실행 프로세스 유무를 확인한 뒤 사람이 처리한다.

## 사용자 외부 설정

원격 생성·push·병합·운영 변경·배포에는 별도 승인이 필요하다.

1. DEADLINE GitHub 저장소 및 origin, main 브랜치, PR 필수 test 체크·직접 push 제한을 설정한다.
2. Docker Hub 저장소를 정하고 Repository Variables에 DOCKERHUB_IMAGE(계정/저장소), DOCKERHUB_USERNAME을 설정한다.
3. Secret DOCKERHUB_TOKEN과 FACTCHAT_API_KEY를 사용자가 직접 등록한다. 키를 문서·채팅·실행 로그에 넣지 않는다.
4. Variables CHATKHU_BASE_URL, CHATKHU_MODEL을 계정에 맞게 확인한다. model 기본값은 없다.
5. Windows/X64 Self-hosted Runner와 personal-hw6 환경을 새 저장소에 안전하게 연결한다. PR 코드를 Runner에서 실행하지 않는다.
6. Docker Hub 이미지가 private이면 Runner에 안전한 pull 인증이 별도로 필요하다. build job의 로그인은 다른 Runner로 전달되지 않는다.
7. 기존 포트·컨테이너·Volume과 충돌하지 않는지 확인한다. 기존 HW3 서비스를 검증용으로 바꾸지 않는다.

## 실제 배포 차단 증명

workflow: `.github/workflows/deploy.yml`.

1. 승인 후 feature branch를 push하고 PR의 test를 통과시켜 main에 병합한다. 정상 test→build→deploy를 확인한다.
2. 같은 실제 배포 workflow를 main에서 Run workflow로 실행하고 gate_failure=true를 선택한다.
3. 이 실행에서만 임시 실패 테스트를 수집한다. test가 실제 실패하고 build와 deploy는 needs 때문에 skipped여야 한다. 두 job의 main/event 조건은 참이며 gate_failure로 직접 skip하는 조건은 없다.
4. run URL·대상 SHA·실패 assertion·전체 job 그래프를 화면에 남긴다. 기존 서비스 SHA가 유지됐고 새 이미지 push·배포가 없음을 확인한다.
5. gate_failure=false로 같은 경로가 정상 통과하는 화면을 확보한다.

PR 브랜치 제한에 의한 skip은 차단 증거가 아니다. 현재 위 원격 실행과 화면은 미확보다.

## 실제 Volume·Health·복구 검증

승인된 새 DEADLINE 대상에서 예시 과제를 등록하고 다시 배포한 뒤 같은 ID·체크 상태를 확인한다. Health가 DB ok와 실제 이미지 SHA를 반환하는지 확인한다. Health 실패용 후보는 별도 새 DEADLINE 검증 대상에서 먼저 검증하고 이전 정상 컨테이너·SHA 복구를 확인한다. 기존 운영 서비스를 고의로 실패시키지 않는다. 첫 배포에는 이전 정상 버전이 없음을 명시한다.

공식 근거: [GitHub needs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-jobs), [Docker Volume](https://docs.docker.com/engine/storage/volumes/). Action SHA는 공식 저장소의 v4.2.2/v5.6.0 태그를 git ls-remote로 확인했다.
