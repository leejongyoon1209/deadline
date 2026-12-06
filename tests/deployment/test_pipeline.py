"""실제 build/deploy job의 성공 의존성을 설정 수준에서 검사한다."""
from pathlib import Path
import yaml

def test_real_deployment_jobs_require_test_success():
    graph = yaml.load(Path('.github/workflows/deploy.yml').read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
    jobs = graph['jobs']
    assert jobs['build']['needs'] == 'test'
    assert jobs['deploy']['needs'] == 'build'
    for job in ('build', 'deploy'):
        condition = jobs[job].get('if', '')
        assert 'always(' not in condition and 'gate_failure' not in condition
        assert 'refs/heads/main' in condition
    assert 'workflow_dispatch' in graph['on']
    assert graph['on']['workflow_dispatch']['inputs']['gate_failure']['default'] == 'false'
    assert 'self-hosted' not in str(jobs['test']['runs-on'])
    assert '${{ secrets.FACTCHAT_API_KEY }}' not in str(jobs['test'])
    assert '${{ secrets.FACTCHAT_API_KEY }}' not in str(jobs['build'])
