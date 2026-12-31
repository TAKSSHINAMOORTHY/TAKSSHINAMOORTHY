"""Refresh the public activity section without using private account data."""
import json
import re
import urllib.request
from pathlib import Path

OWNER = 'TAKSSHINAMOORTHY'
BEGIN = '<!-- activity:start -->'
END = '<!-- activity:end -->'


def api(path):
    req = urllib.request.Request('https://api.github.com/users/' + OWNER + path,
                                 headers={'User-Agent': 'public-profile-refresh'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def render(user, repos):
    own = [r for r in repos if not r['private'] and not r['fork']
           and r['owner']['login'].lower() == OWNER.lower() and r['name'].lower() != OWNER.lower()]
    stars = sum(r['stargazers_count'] for r in own)
    forks = sum(r['forks_count'] for r in own)
    recent = sorted((r for r in own if not r['archived'] and r['pushed_at']
                     and re.fullmatch(r'[A-Za-z0-9_.-]+', r['name'])),
                    key=lambda r: r['pushed_at'], reverse=True)[:3]
    lines = [BEGIN, '| Public repos | Stars received | Forks received | Followers |',
             '| :---: | :---: | :---: | :---: |',
             f"| **{user['public_repos']}** | **{stars}** | **{forks}** | **{user['followers']}** |",
             '', '### <img src="./assets/branch.svg" width="28" height="28" align="absmiddle" alt=""> Recently updated projects', '']
    for r in recent:
        name = r['name']
        lines.append(f"- [{name}](https://github.com/{OWNER}/{name}) · {r['pushed_at'][:10]}")
    return '\n'.join(lines + [END])


def main():
    user = api('')
    repos = []
    for page in range(1, 101):
        batch = api(f'/repos?type=owner&per_page=100&page={page}')
        repos.extend(batch)
        if len(batch) < 100:
            break
    if not repos or len(repos) < user['public_repos']:
        raise RuntimeError('Incomplete public data')
    path = Path('README.md')
    old = path.read_text()
    if old.count(BEGIN) != 1 or old.count(END) != 1 or old.index(BEGIN) >= old.index(END):
        raise ValueError('Expected one activity section')
    path.write_text(old.split(BEGIN)[0] + render(user, repos) + old.split(END)[1])


if __name__ == '__main__':
    main()

