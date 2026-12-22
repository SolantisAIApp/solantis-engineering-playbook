"""An imitated GitHub made of local git repos and a gh command."""

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PLAYBOOK_FOLDER = Path(__file__).parents[1]
APP_SLUG = 'playbook-test-app'
IDENTITY = {
    'GIT_AUTHOR_NAME': 'Test',
    'GIT_AUTHOR_EMAIL': 'test@example.com',
    'GIT_COMMITTER_NAME': 'Test',
    'GIT_COMMITTER_EMAIL': 'test@example.com',
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_SYSTEM': os.devnull,
}


def run_git(folder: Path, *arguments: str) -> str:
    """Run git in a folder, without the user's own git settings.

    Args:
        folder: The folder to run it in.
        arguments: What to pass to git.

    Returns:
        What git printed.
    """
    result = subprocess.run(
        ['git', *arguments],
        cwd=folder,
        env=os.environ | IDENTITY,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


@dataclass
class ImitatedGithub:
    """Repos and PRs in a temporary folder, with a copy of the playbook."""

    folder: Path

    def __post_init__(self) -> None:
        """Create the gh command, the empty state and the playbook copy."""
        gh_command = self.folder / 'bin/gh'
        gh_command.parent.mkdir(parents=True)
        gh_command.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{__file__}" '
            f'"{self.state_file}" "$@"\n'
        )
        gh_command.chmod(0o755)
        self.write_state({'repos': [], 'pulls': []})
        for name in ('src', 'global'):
            shutil.copytree(
                PLAYBOOK_FOLDER / name,
                self.playbook / name,
                ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'),
            )
        run_git(self.playbook, 'init', '--quiet', '-b', 'main')
        self.commit(self.playbook)

    @property
    def state_file(self) -> Path:
        """The file that holds the repos and the PRs."""
        return self.folder / 'state.json'

    @property
    def playbook(self) -> Path:
        """The temporary copy of the playbook."""
        return self.folder / 'playbook'

    def read_state(self) -> dict[str, Any]:
        """Read the repos and the PRs."""
        state: dict[str, Any] = json.loads(self.state_file.read_text())
        return state

    def write_state(self, state: dict[str, Any]) -> None:
        """Save the repos and the PRs."""
        self.state_file.write_text(json.dumps(state))

    def commit(self, folder: Path) -> None:
        """Commit every change in a folder."""
        run_git(folder, 'add', '--all')
        run_git(folder, 'commit', '--quiet', '-m', 'Change files')

    def add_repo(self, name: str, project_folder: Path) -> Path:
        """Put a project folder on the imitated GitHub.

        Args:
            name: The name of the repo.
            project_folder: The files of its first commit.

        Returns:
            The bare repo that stands for the one on GitHub.
        """
        run_git(project_folder, 'init', '--quiet', '-b', 'main')
        self.commit(project_folder)
        bare_repo = self.folder / 'github' / f'{name}.git'
        run_git(
            self.folder, 'clone', '-q', '--bare', str(project_folder),
            str(bare_repo),
        )  # fmt: skip
        self.register_repo(name, bare_repo)
        return bare_repo

    def register_repo(self, name: str, bare_repo: Path) -> None:
        """Add a repo to the list the GitHub App can access."""
        state = self.read_state()
        repo = {'full_name': f'owner/{name}', 'clone_url': str(bare_repo)}
        state['repos'].append(repo)
        self.write_state(state)

    def run_update_repos(self) -> subprocess.CompletedProcess[str]:
        """Run the command from the temporary copy of the playbook."""
        search_path = f'{self.folder / "bin"}{os.pathsep}{os.environ["PATH"]}'
        environment = {
            'PATH': search_path,
            'PYTHONPATH': str(self.playbook / 'src'),
            'PYTHONDONTWRITEBYTECODE': '1',
            'PLAYBOOK_APP_SLUG': APP_SLUG,
        }
        code = (
            'from engineering_playbook.update import run_update_repos; '
            'run_update_repos()'
        )
        result = subprocess.run(
            [sys.executable, '-c', code],
            cwd=self.playbook,
            env=os.environ | IDENTITY | environment,
            capture_output=True,
            text=True,
        )
        return result


def answer_request(state_file: Path, arguments: list[str]) -> None:
    """Answer one call of the gh command, like the GitHub API does.

    Args:
        state_file: The file that holds the repos and the PRs.
        arguments: What was passed to gh.
    """
    state = json.loads(state_file.read_text())
    fields = dict(
        arguments[index + 1].split('=', 1)
        for index, argument in enumerate(arguments)
        if argument == '--raw-field'
    )
    path = next(part for part in arguments if '/' in part.split('?')[0])
    path = path.split('?')[0].strip('/')
    method = 'GET'
    if '--method' in arguments:
        method = arguments[arguments.index('--method') + 1]
    if method == 'GET' and path == 'installation/repositories':
        print(json.dumps([{'repositories': state['repos']}]))
        return
    owner, name, resource = path.removeprefix('repos/').split('/')[:3]
    if resource != 'pulls':
        sys.exit(f'unknown request {method} {path}')
    repo_name = f'{owner}/{name}'
    if method == 'GET':
        pulls = [
            pull
            for pull in state['pulls']
            if pull['repo'] == repo_name and pull['state'] == 'open'
        ]
        print(json.dumps([pulls]))
    elif method == 'POST':
        pull = {
            'repo': repo_name,
            'number': len(state['pulls']) + 1,
            'state': 'open',
            'title': fields['title'],
            'body': fields['body'],
            'head': {'ref': fields['head']},
            'base': {'ref': fields['base']},
            'user': {'login': f'{APP_SLUG}[bot]'},
        }
        state['pulls'].append(pull)
        state_file.write_text(json.dumps(state))
        print(json.dumps(pull))
    elif method == 'PATCH':
        number = int(path.split('/')[-1])
        state['pulls'][number - 1] |= fields
        state_file.write_text(json.dumps(state))
        print(json.dumps(state['pulls'][number - 1]))


if __name__ == '__main__':
    answer_request(Path(sys.argv[1]), sys.argv[2:])
