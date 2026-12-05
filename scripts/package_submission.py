"""추적 파일과 실제 이력만 묶는다. 비밀·DB·개발 환경은 포함하지 않는다."""
from pathlib import Path
import json
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'StudentID_Name_HW6.zip'

def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', '-C', str(ROOT), *args])

def main():
    files = [Path(p) for p in git('ls-files', '-z').decode('utf-8').split('\0') if p]
    banned_parts = {'.git', '.venv', '__pycache__', '.pytest_cache', 'data', 'artifacts', 'actions-runner', 'logs'}
    selected = []
    for path in files:
        if banned_parts.intersection(path.parts) or path.suffix in ('.zip', '.db', '.sqlite', '.sqlite3', '.pem', '.key'):
            raise RuntimeError(f'제출 금지 파일이 추적됩니다: {path}')
        if path.name.startswith('.env') and path.name != '.env.example':
            raise RuntimeError('실제 환경 파일은 제출할 수 없습니다.')
        content = (ROOT / path).read_bytes()
        if path.suffix not in ('.pdf', '.jpg', '.png') and re.search(rb'sk-[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----', content):
            raise RuntimeError(f'비밀 패턴 확인 필요: {path}')
        selected.append(path)
    commit = git('rev-parse', 'HEAD').decode().strip()
    with zipfile.ZipFile(DESTINATION, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in selected:
            archive.write(ROOT / path, path.as_posix())
        archive.writestr('COMMITS.txt', git('log', '--format=%h %s'))
        archive.writestr('SUBMISSION.txt', ('DEADLINE HW6 제출 초안\n'
            '학번·이름을 확인한 뒤 파일명을 확정하세요.\n'
            f'소스 스냅샷: {commit}\n'
            '실제 LLM·Docker·원격 배포·PR·타인 실행 증거는 아직 남아 있습니다.\n').encode('utf-8'))
    with zipfile.ZipFile(DESTINATION) as archive:
        assert archive.testzip() is None
        assert 'README.md' in archive.namelist()
        assert 'output/pdf/HW6_report.pdf' in archive.namelist()
    print(json.dumps({'archive': str(DESTINATION), 'tracked_files': len(selected), 'commit': commit, 'bytes': DESTINATION.stat().st_size}, ensure_ascii=False))

if __name__ == '__main__':
    main()
