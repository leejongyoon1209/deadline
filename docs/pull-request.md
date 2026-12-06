# PR 준비안

제안 제목: `feat: build DEADLINE assignment management MVP`

공지에서 뽑은 과제 후보를 사용자가 검토한 후 등록하고, 마감·진행률·제출 상태를 한 화면에서 관리할 수 있도록 했다. SQLite CRUD, 선택 과목명, 근거 검증·JSON 재시도·Fallback·운영 통계와 Health를 제공한다. Docker Volume과 test→build→deploy, 이미지 SHA 검증·이전 컨테이너 복구를 구성했다.

검증: 전체 82 pytest 통과, 외부 통신 차단 상태에서도 82 통과. 로컬 브라우저의 분석·수정·등록·체크·완료와 실제 Docker 빌드·교체 후 Volume 유지·격리 unhealthy rollback을 확인했다. Windows와 Linux 컨테이너에서 각각82개 테스트가 통과했다. 세 실제 서브에이전트 리뷰에서 채택한 결함은 별도 실패 테스트와 fix 커밋으로 처리했다. 최초 34개 테스트는 변경하지 않았다.

남은 외부 검증: 실제 ChatKHU 키·model·공지 실행, Runner·Docker Hub·원격 main workflow 배포 차단/성공 화면, 다른 사용자의 실행. 원격 생성·push·PR·병합은 아직 하지 않았다. 각 미실시 항목을 성공 증거로 제시하지 않는다.

증거: docs/evidence/tdd.md, verification.md, docs/reviews/results.md, docs/deployment.md, output/pdf/HW6_report.pdf.
