# 실제 Docker 검증

기준: 2026-12-06, Asia/Seoul. 기능·업무 로직·테스트 기대값을 수정하지 않았다. 원격 저장소·push·PR 병합·원격 배포·계정 설정은 수행하지 않았다.

## 실제 실행 결과

| 검증 | 결과 |
|---|---|
| 엔진 | Docker Desktop desktop-linux / Server 29.8.2, 로컬 named pipe |
| 빌드 | deadline-hw6:verify-1de949b-74acc9 성공 |
| 소스 SHA | 1de949bb4297f789cc11753ba671fe75685b674a |
| 실행 | http://127.0.0.1:18860, Docker Health healthy, DB ok, schema 1, SHA 일치 |
| 사용자 권한 | 컨테이너 UID 10001 |
| 데이터 | 과제 ID 1·체크리스트 2개·진행률 50% 등록 |
| 교체 | 초기/교체 컨테이너 ID가 다름, 같은 Volume 사용 |
| 영속성 | 같은 ID·제목·체크 상태·진행률·분석 통계 유지 |
| 비밀 제외 | 이미지 환경에 FACTCHAT_API_KEY 없음, /app/.env 없음, DB는 /data에만 존재 |
| Fallback | 연결 변수 3개를 비운 컨테이너에서 비민감 예시 3건. 호출 0·실패 0·제외 0·Fallback 3 |
| 자동 등록 방지 | 3건 분석 후 과제 0개. 이후 검증자가 명시적으로 등록 |
| Linux 테스트 | 같은 런타임 기반 별도 테스트 이미지에서 비루트로 82 passed, warning 1 |
| Windows 테스트 | 82 passed, warning 1. pip check 정상, 최초 34개 테스트 불변 |

실제 세부 값은 docker-validation.json, 실제 Fallback 원문·결과는 fallback-docker.json에 있다. 이 세 예시는 직접 작성한 기능 검증용 공지이며 실제 교수 공지·실제 LLM 호출 결과로 주장하지 않는다. 연도 없는 예시와 UTC 마감 예시는 날짜를 미확정으로 남겼다.

## 실제 Health 실패와 복구

별도 포트 18861, 별도 컨테이너·Volume에서 실제 app.deployment.deploy 함수를 사용했다. 정상 이미지를 먼저 실행하고 과제를 저장했다. 동일 앱 코드를 기반으로 CMD/HEALTHCHECK만 고장 낸 검증 이미지를 만들었다. 후보는 실제 unhealthy가 됐고 HTTP /health는 응답하지 않았다. 배포 함수가 후보를 제거하고 이전 컨테이너를 원래 이름으로 복구·시작했다. 이전 컨테이너 ID, DB·SHA Health, 저장 과제 ID를 확인했다.

새 이미지는 로컬 빌드이므로 이 검증에서만 pull 명령을 로컬 image inspect로 대체했다. 실제 Docker run/stop/rename/rm/start, HTTP Health, DB 보존은 수행했다. Docker Hub 인증·push·pull 또는 GitHub 원격 배포 성공을 검증한 것은 아니다. 롤백용 정상 컨테이너는 검증 후 중지했고 Volume과 이미지는 보존했다.

## 기존 리소스 보호

기존 컨테이너·이미지·Volume 목록을 먼저 저장했다. 조작 대상은 이번 실행에서 생성한 고유 DEADLINE 이름·ID로만 제한했다. 기존 ID에 대한 중단·삭제, 이미지 삭제, Volume 삭제, prune은 실행하지 않았다.

엔진 통계는 검증 전 367개/실행 3개, 검증 후 370개/실행 4개였다. CLI 가시 목록은 검증 전 330개/실행 0개로 엔진 통계와 차이가 있었다. 원인은 미확인이다. 가시 330개 전체의 ID·이미지·실행 상태·시작 시각이 그대로임을 비교했고 기존 이미지·Volume 집합도 모두 보존됐다. 통계 차이를 리소스 삭제로 해석하거나 미조회 리소스를 개별 확인했다고 주장하지 않는다.

남겨 둔 이번 검증 리소스:

- 실행 중: deadline-hw6-verify-20261206-74acc9-app (18860)
- 중지: 같은 접두사의 app-initial, rollout
- Volume: 같은 접두사의 data, rollout-data
- 이미지: verify-1de949b-74acc9, 해당 unhealthy/tests 태그

## 아직 미완료

실제 ChatKHU 키·model 확인과 실호출 3건, GitHub Repository/병합 PR 링크, 실제 Actions test 실패에 따른 build/deploy skipped 화면과 정상 성공 화면, 다른 사용자의 실행 검증이다. 로컬 Docker 결과를 GitHub 배포 증거로 대체하지 않는다.

실제 Docker 대시보드 화면은 docker-service.jpg, 실제 DB·SHA Health 화면은 docker-health.jpg에 저장했다. GitHub Actions 차단·성공 스크린샷이 아니다.
