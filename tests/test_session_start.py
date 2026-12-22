"""Acceptance test of the script that Claude Code runs at session start."""

import json
import os
import subprocess
from pathlib import Path

from imitated_github import (
    IDENTITY,
    PLAYBOOK_FOLDER,
    ImitatedGithub,
    run_git,
)

SCRIPT = 'hooks/update-at-session-start.sh'
GITHUB_ADDRESS = 'https://github.com/SolantisAIApp/'
UPDATE_PR = f'{GITHUB_ADDRESS}repo-clean/pull/7'


def write_git_settings(settings_file: Path, upstream_folder: Path) -> None:
    """Make git read the repos of the organization from a local folder."""
    settings_file.write_text(
        f'[url "{upstream_folder}/"]\n\tinsteadOf = {GITHUB_ADDRESS}\n'
    )


def start_session(
    script: Path, session_folder: Path, home: Path, github: ImitatedGithub
) -> str:
    """Run the script like Claude Code does, and return the owner's line."""
    environment = {
        'HOME': str(home),
        'PATH': f'{github.folder / "bin"}{os.pathsep}{os.environ["PATH"]}',
        'GIT_CONFIG_GLOBAL': str(github.folder / 'gitconfig'),
    }
    hook_input = {'cwd': str(session_folder), 'source': 'startup'}
    result = subprocess.run(
        [script],
        input=json.dumps(hook_input),
        env=os.environ | IDENTITY | environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    answer = json.loads(result.stdout)
    assert list(answer) == ['systemMessage'], result.stdout
    line: str = answer['systemMessage']
    return line


def read_files(folder: Path) -> dict[str, bytes]:
    """Read every file in a folder, except what git and Python keep there."""
    files = {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in folder.rglob('*')
        if path.is_file()
        and not {'.git', '__pycache__'} & set(path.relative_to(folder).parts)
    }
    return files


# The inputs are generated, because the test needs uncommitted changes and an
# upstream that can't be reached.
def test_session_start_updates_the_rules_and_only_a_clean_main(
    tmp_path: Path,
) -> None:
    github = ImitatedGithub(tmp_path / 'imitated')
    upstream_folder = github.folder / 'github'
    write_git_settings(github.folder / 'gitconfig', upstream_folder)
    retired_rule = github.playbook / 'global/rules/retired.md'
    retired_rule.write_text('retired rule\n')
    github.commit(github.playbook)
    playbook_upstream = upstream_folder / 'solantis-engineering-playbook.git'
    run_git(
        tmp_path, 'clone', '-q', '--bare', str(github.playbook),
        str(playbook_upstream),
    )  # fmt: skip

    home = tmp_path / 'home'
    claude_folder = home / '.claude'
    backups = claude_folder / 'backups'
    for name in ('playbook-2026-12-16-114257', 'playbook-2026-12-18-105616'):
        (backups / name).mkdir(parents=True)
        (backups / name / 'CLAUDE.md').write_text('old backup\n')
    (backups / 'other.json').write_text('not from the playbook\n')
    (claude_folder / 'settings.json').write_text('{"theme": "dark"}\n')
    (claude_folder / 'rules').mkdir()
    (claude_folder / 'rules/own.md').write_text('own rule\n')
    start_session(PLAYBOOK_FOLDER / 'global' / SCRIPT, tmp_path, home, github)
    assert (claude_folder / 'rules/retired.md').exists()

    (claude_folder / 'CLAUDE.md').write_text('edited on this Mac\n')
    retired_rule.unlink()
    (github.playbook / 'global/rules/python.md').write_text('new rule\n')
    github.commit(github.playbook)
    run_git(github.playbook, 'push', '-q', str(playbook_upstream), 'main')

    repos: dict[str, Path] = {}
    for name in ('repo-clean', 'repo-uncommitted', 'repo-branch'):
        source = tmp_path / 'source' / name
        source.mkdir(parents=True)
        (source / 'app.txt').write_text('version 0\n')
        bare_repo = github.add_repo(name, source)
        repos[name] = tmp_path / name
        run_git(tmp_path, 'clone', '-q', str(bare_repo), name)
        run_git(
            repos[name], 'remote', 'set-url', 'origin',
            f'{GITHUB_ADDRESS}{name}.git',
        )  # fmt: skip
        for version in (1, 2, 3):
            (source / 'app.txt').write_text(f'version {version}\n')
            github.commit(source)
        run_git(source, 'push', '-q', str(bare_repo), 'main')
    (repos['repo-uncommitted'] / 'app.txt').write_text('unfinished\n')
    run_git(repos['repo-branch'], 'switch', '-q', '-c', 'feat/new-page')
    (repos['repo-branch'] / 'draft.txt').write_text('draft\n')
    state = github.read_state()
    state['pulls'].append(
        {
            'repo': 'SolantisAIApp/repo-clean',
            'state': 'open',
            'html_url': UPDATE_PR,
            'head': {'ref': 'chore/update-playbook-abc1234'},
            'user': {'login': 'playbook-test-app[bot]'},
        }
    )
    github.write_state(state)
    old_commits = {
        name: run_git(repo, 'rev-parse', 'HEAD') for name, repo in repos.items()
    }

    script = claude_folder / SCRIPT
    lines = {
        name: start_session(script, repo, home, github)
        for name, repo in repos.items()
    }

    assert lines == {
        'repo-clean': (
            'Playbook: 2 files updated and 1 deleted in ~/.claude. '
            'repo-clean: main updated, 3 commits. '
            f'Open update PR: {UPDATE_PR}'
        ),
        'repo-uncommitted': (
            'Playbook: ~/.claude is current. '
            'repo-uncommitted: main is 3 commits behind. '
            'Commit your changes, then run git pull.'
        ),
        'repo-branch': (
            'Playbook: ~/.claude is current. '
            'repo-branch: local main updated, 3 commits. '
            'Your branch feat/new-page is unchanged.'
        ),
    }

    installed_files = read_files(claude_folder)
    for file_path, content in read_files(github.playbook / 'global').items():
        assert installed_files[file_path] == content, file_path
    assert 'rules/retired.md' not in installed_files
    assert installed_files['settings.json'] == b'{"theme": "dark"}\n'
    assert installed_files['rules/own.md'] == b'own rule\n'
    [backup] = backups.glob('playbook-*')
    assert (backup / 'CLAUDE.md').read_text() == 'edited on this Mac\n'
    assert (backup / 'rules/retired.md').read_text() == 'retired rule\n'
    assert (backups / 'other.json').exists()

    for name, repo in repos.items():
        upstream_main = run_git(
            upstream_folder / f'{name}.git', 'rev-parse', 'main'
        )
        local_main = run_git(repo, 'rev-parse', 'main')
        if name == 'repo-uncommitted':
            assert local_main == old_commits[name]
        else:
            assert local_main == upstream_main
    assert read_files(repos['repo-clean']) == {'app.txt': b'version 3\n'}
    assert read_files(repos['repo-uncommitted']) == {'app.txt': b'unfinished\n'}
    assert read_files(repos['repo-branch']) == {
        'app.txt': b'version 0\n',
        'draft.txt': b'draft\n',
    }
    branch_repo = repos['repo-branch']
    open_branch = run_git(branch_repo, 'branch', '--show-current')
    assert open_branch == 'feat/new-page\n'
    branch_commit = run_git(branch_repo, 'rev-parse', 'HEAD')
    assert branch_commit == old_commits['repo-branch']

    write_git_settings(github.folder / 'gitconfig', tmp_path / 'missing')
    for repo in repos.values():
        files_before = read_files(repo)
        assert start_session(script, repo, home, github) == (
            "Playbook: not updated, GitHub can't be reached. "
            'The installed rules still work.'
        )
        assert read_files(repo) == files_before
    assert read_files(claude_folder) == installed_files
