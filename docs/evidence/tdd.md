# 자율 개발 TDD 실제 기록

공개 문서 정리 시 JUnit 5개의 hostname을 redacted로 익명화하고 줄 끝을 LF로 정리했다. XML로 해석한 테스트명·입력·결과·건수·시간은 동일하며 커밋 SHA도 유지했다. 원본은 Git에서 제외된 로컬 artifacts/publication-originals/에 보존했다. 상세 범위는 [공개 파일 점검](../publication-audit.md)에 있다.

명령: `.venv/Scripts/python -X utf8 -m pytest -q --tb=short --color=no --junitxml=artifacts/latest-pytest.xml`

테스트와 구현 커밋을 분리한다. 표의 SHA는 해당 결과 후 생성한 실제 로컬 커밋이다. 초기 34건의 상세 기록은 step1-red.md와 step1-green.md에 있다.

| 단위 | 단계 | 전체 | 통과 | 실패 | 오류/skip | SHA |
|---|---|---:|---:|---:|---|---|
| scheduling | RED | 51 | 34 | 17 | 0/0 | 01e37e2 |
| scheduling | GREEN | 51 | 51 | 0 | 0/0 | 0dd33d3 |
| extraction | RED | 64 | 51 | 13 | 0/0 | 2ecbf56 |
| extraction | GREEN | 64 | 64 | 0 | 0/0 | 20bbd0e |
| service | RED | 70 | 64 | 6 | 0/0 | 5cd7375 |
| service | GREEN | 70 | 70 | 0 | 0/0 | 4f5cb2c |
| dashboard | RED | 71 | 70 | 1 | 0/0 | e012636 |
| dashboard | GREEN | 71 | 71 | 0 | 0/0 | 031242d |
| rollout | RED | 75 | 72 | 3 | 0/0 | 368aef6 |
| rollout | GREEN | 75 | 75 | 0 | 0/0 | ab3b2df |
| pipeline | RED | 76 | 75 | 1 | 0/0 | 51ee4ce |
| pipeline | GREEN | 76 | 76 | 0 | 0/0 | 60ae240 |
| review-regressions | RED | 82 | 76 | 6 | 0/0 | 6289386 |
| review-regressions | GREEN | 82 | 82 | 0 | 0/0 | 109415b |
