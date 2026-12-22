"""Commands that update the copied files in one project or in every repo."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any

from engineering_playbook.install import (
    GLOBAL_FOLDER,
    has_same_mode,
    print_changes,
)
from engineering_playbook.session_start import BRANCH_START, ORGANIZATION

REPO_NAME = 'solantis-engineering-playbook'
PLAYBOOK_URL = f'https://github.com/{ORGANIZATION}/{REPO_NAME}'
NOTE_START = 'Copied from global/'
COPY_PATTERNS = (
    '.claude/rules/global/*.md',
    '.claude/agents/*.md',
    '.claude/hooks/*.sh',
    '.claude/shared/*.md',
)
README = 'README.md'
PR_TEMPLATE = '.github/pull_request_template.md'

# Everything that an update can change in a project, relative to its root.
UPDATED_PATHS = ('.claude', PR_TEMPLATE)

# The lines around the list of slash commands in the playbook's README. An
# update finds the list by them.
LIST_START = (
    f'<!-- Slash commands, written by {REPO_NAME}. Updates replace everything '
    'down to the line "End of the slash commands". -->'
)
LIST_END = '<!-- End of the slash commands -->'
PR_TITLE = 'Update the playbook files'


class Outcome(StrEnum):
    """What happened to one repo."""

    CURRENT = 'current'
    OPENED = 'opened'
    EXTENDED = 'extended'
    FAILED = 'failed'


@dataclass
class Repo:
    """A repo the GitHub App can access."""

    full_name: str
    clone_url: str


@dataclass
class UpdatePr:
    """An open PR with updated copied files."""

    number: int
    branch: str


def select_project_files(project_folder: Path) -> dict[Path, Path]:
    """Choose which global files a project needs.

    Every project gets the main rules, the rule files and the agents. It gets
    the hooks, the shared files and the PR template only where it already has
    a copy.

    Args:
        project_folder: The root folder of the project.

    Returns:
        The path of each copy in that folder, with its original file.
    """
    claude_path = Path('.claude')
    rules_path = claude_path / 'rules/global'
    copies = {rules_path / 'how-we-work.md': GLOBAL_FOLDER / 'CLAUDE.md'}
    for original in sorted(GLOBAL_FOLDER.glob('rules/*.md')):
        copies[rules_path / original.name] = original
    for original in sorted(GLOBAL_FOLDER.glob('agents/*.md')):
        copies[claude_path / 'agents' / original.name] = original
    for pattern in ('hooks/*.sh', 'shared/*.md'):
        for original in sorted(GLOBAL_FOLDER.glob(pattern)):
            file_path = claude_path / original.relative_to(GLOBAL_FOLDER)
            if (project_folder / file_path).exists():
                copies[file_path] = original
    if (project_folder / PR_TEMPLATE).exists():
        template = GLOBAL_FOLDER / 'templates/pull_request_template.md'
        copies[Path(PR_TEMPLATE)] = template
    return copies


def add_origin_note(original: Path) -> str:
    """Add a note to a file's text that says where its original is.

    Args:
        original: The global file to copy.

    Returns:
        The file's text with the note on the first line that can hold it.
    """
    origin = original.relative_to(GLOBAL_FOLDER.parent).as_posix()
    note = f'Copied from {origin} in {REPO_NAME}. Change it there, not here.'
    lines = original.read_text(encoding='utf-8').splitlines(keepends=True)
    if original.suffix == '.sh':
        position = 1
        note_line = f'# {note}\n'
    else:
        has_settings = lines[0] == '---\n'
        position = lines.index('---\n', 1) + 1 if has_settings else 0
        note_line = f'<!-- {note} -->\n'
    text = ''.join([*lines[:position], note_line, *lines[position:]])
    return text


def has_origin_note(file: Path) -> bool:
    """Check whether a file says that it was copied from a global file.

    Args:
        file: The file in a project.

    Returns:
        Whether one of its lines is the note about its original.
    """
    note_end = f' in {REPO_NAME}. Change it there, not here.'
    for line in file.read_text(encoding='utf-8').splitlines():
        comment = line.removeprefix('<!-- ').removeprefix('# ')
        comment = comment.removesuffix(' -->')
        if comment.startswith(NOTE_START) and comment.endswith(note_end):
            return True
    return False


def read_commands(skills_folder: Path) -> list[str]:
    """Read the slash commands of a folder.

    Args:
        skills_folder: The folder with one folder for each slash command.

    Returns:
        A line for each command, sorted by name. It shows the name, the
        argument hint and the first sentence of the description.
    """
    command_lines: dict[str, str] = {}
    for skill_file in skills_folder.glob('*/SKILL.md'):
        # Read the fields between the two "---" lines at the top. The text
        # below them is the prompt of the command and isn't read.
        lines = skill_file.read_text(encoding='utf-8').splitlines()
        fields: dict[str, str] = {}
        for line in lines[1 : lines.index('---', 1)]:
            field, _, value = line.partition(':')
            value = value.strip()
            if value[:1] in ('"', "'") and value[-1] == value[0]:
                value = value[1:-1]
            fields[field] = value

        name = fields['name']
        description = fields['description']
        if description[:1] in ('', '>', '|'):
            raise ValueError(f'/{name} needs its description on one line')
        command = f'/{name} {fields.get("argument-hint", "")}'.strip()
        first_sentence = description.split('. ')[0].removesuffix('.')
        command_lines[name] = f'- `{command}`: {first_sentence}.'
    sorted_lines = [command_lines[name] for name in sorted(command_lines)]
    return sorted_lines


def write_command_list(readme: str) -> str:
    """Write the current list of slash commands into the text of a README.

    Args:
        readme: The text of the README, with the two lines around the list.

    Returns:
        The text with the current list in place of the old one.
    """
    commands = '\n'.join(read_commands(GLOBAL_FOLDER / 'skills'))
    command_list = f'{LIST_START}\n## Slash commands\n\n{commands}\n{LIST_END}'

    # With a line around the list missing or repeated, it isn't clear which
    # text belongs to the list. Stop, so no other text is lost.
    marker_counts = (readme.count(LIST_START), readme.count(LIST_END))
    start = readme.find(LIST_START)
    end = readme.find(LIST_END)
    if marker_counts != (1, 1) or end < start:
        raise ValueError(
            f'{README} needs exactly one line {LIST_START} and one line '
            f'{LIST_END} below it'
        )
    text_after = readme[end + len(LIST_END) :]
    new_readme = f'{readme[:start]}{command_list}{text_after}'
    return new_readme


def update_project(project_folder: Path) -> list[Path]:
    """Update a project's copies of the global files.

    A file without the note about its original belongs to the project and
    stays as it is. The playbook itself gets links to its rules and agents
    instead of copies, and the list of slash commands in its README.

    Args:
        project_folder: The root folder of the project.

    Returns:
        The files that were added, changed or removed, relative to the
        project's root folder.
    """
    copies = select_project_files(project_folder)
    # The playbook is the project if its root folder holds the global files.
    playbook_folder = GLOBAL_FOLDER.parent
    is_playbook = project_folder.resolve() == playbook_folder.resolve()
    changed_files: list[Path] = []
    for file_path, original in copies.items():
        target = project_folder / file_path
        # A link outside the playbook belongs to the project. Writing to it
        # would overwrite the file that it points to.
        is_link = target.is_symlink()
        if is_link and not is_playbook:
            continue
        if target.exists() and not is_link and not has_origin_note(target):
            continue
        if is_playbook and file_path != Path(PR_TEMPLATE):
            link_folder = playbook_folder / file_path.parent
            link = original.relative_to(link_folder, walk_up=True)
            if is_link and target.readlink() == link:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.unlink(missing_ok=True)
            target.symlink_to(link)
            changed_files.append(file_path)
            continue
        text = add_origin_note(original)
        if target.exists():
            same_content = target.read_text(encoding='utf-8') == text
            if same_content and has_same_mode(target, original):
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        shutil.copymode(original, target)
        changed_files.append(file_path)
    # Delete each copy whose original is gone from global/, and in the playbook
    # each link that leads nowhere. The project's own files are in the same
    # folders, but don't have the note.
    for pattern in COPY_PATTERNS:
        for target in sorted(project_folder.glob(pattern)):
            file_path = target.relative_to(project_folder)
            is_own_link = target.is_symlink() and not is_playbook
            if file_path in copies or is_own_link:
                continue
            is_broken_link = is_playbook and not target.exists()
            if is_broken_link or has_origin_note(target):
                target.unlink()
                changed_files.append(file_path)
    # Only the playbook's README lists the slash commands. The READMEs of the
    # other projects describe their product and are never changed.
    if is_playbook:
        readme = project_folder / README
        old_text = readme.read_text(encoding='utf-8')
        new_text = write_command_list(old_text)
        if new_text != old_text:
            readme.write_text(new_text, encoding='utf-8')
            changed_files.append(Path(README))
    return changed_files


def run_command(folder: Path, *command: str) -> str:
    """Run a command and keep its output out of the log.

    Args:
        folder: The folder to run it in.
        command: The program and its arguments.

    Returns:
        What the command printed.
    """
    result = subprocess.run(
        command, cwd=folder, capture_output=True, text=True, check=True
    )
    return result.stdout


def read_pages(folder: Path, path: str) -> list[Any]:
    """Read every page of a list from the GitHub API.

    Args:
        folder: The folder to run the request in.
        path: The path of the API request.

    Returns:
        The parsed answer of each page.
    """
    answer = run_command(folder, 'gh', 'api', '--paginate', '--slurp', path)
    pages: list[Any] = json.loads(answer)
    return pages


def list_repos(folder: Path) -> list[Repo]:
    """List the repos the owner selected for the GitHub App.

    Args:
        folder: The folder to run the request in.

    Returns:
        The name and the address of each repo.
    """
    pages = read_pages(folder, '/installation/repositories?per_page=100')
    repos = [
        Repo(repo['full_name'], repo['clone_url'])
        for page in pages
        for repo in page['repositories']
    ]
    return repos


def find_open_pr(folder: Path, repo: Repo, app_slug: str) -> UpdatePr | None:
    """Find the update PR that still waits for a merge.

    Args:
        folder: The folder to run the request in.
        repo: The repo to search.
        app_slug: The name of the GitHub App in its web address.

    Returns:
        The oldest open update PR of the app, or nothing without one.
    """
    path = f'/repos/{repo.full_name}/pulls'
    query = 'state=open&sort=created&direction=asc&per_page=100'
    for page in read_pages(folder, f'{path}?{query}'):
        for pull in page:
            branch = pull['head']['ref']
            is_from_app = pull['user']['login'] == f'{app_slug}[bot]'
            if is_from_app and branch.startswith(BRANCH_START):
                update_pr = UpdatePr(pull['number'], branch)
                return update_pr
    return None


def stage_update(clone: Path) -> bool:
    """Update the copied files of a clone and stage what changed.

    Args:
        clone: The clone of the repo.

    Returns:
        Whether a copied file was outdated.
    """
    update_project(clone)
    # Git stops with an error for a path that doesn't exist, and a repo can be
    # without a PR template.
    paths = [path for path in UPDATED_PATHS if (clone / path).exists()]
    run_command(clone, 'git', 'add', '--all', '--', *paths)
    staged_files = run_command(clone, 'git', 'diff', '--cached', '--name-only')
    has_changes = staged_files != ''
    return has_changes


def write_description(clone: Path, commit: str) -> str:
    """Write the description of an update PR.

    Args:
        clone: The clone of the repo, on the branch of the PR.
        commit: The playbook commit the files come from.

    Returns:
        Why the PR exists, its changed files and a link to the commit.
    """
    changed_files = run_command(
        clone, 'git', 'diff', '--name-only', 'origin/main...HEAD'
    )
    if not changed_files:
        description = (
            'This PR has no changes, because the copied files on `main` match '
            f'their originals in `{REPO_NAME}`. You can close it.\n'
        )
        return description
    file_list = '\n'.join(f'- `{path}`' for path in changed_files.splitlines())
    description = (
        f'The rules for Claude changed in `{REPO_NAME}`. This PR brings the '
        'copied files in this repo up to date, so that Claude follows the '
        'current rules here.\n\n'
        f'Changed files:\n\n{file_list}\n\n'
        f'They come from the playbook commit [{commit[:7]}]'
        f'({PLAYBOOK_URL}/commit/{commit}). To change one of them, change its '
        'original there.\n'
    )
    return description


def update_repo(repo: Repo, app_slug: str, commit: str, clone: Path) -> Outcome:
    """Open an update PR in one repo, or add a commit to the open one.

    Args:
        repo: The repo to update.
        app_slug: The name of the GitHub App in its web address.
        commit: The playbook commit the files come from.
        clone: The empty folder to clone the repo to.

    Returns:
        What happened to the repo.
    """
    # Clone the main branch and write the current text of every global file
    # into its copy there. If git sees no change, main is current.
    run_command(clone, 'git', 'clone', '--branch', 'main', repo.clone_url, '.')
    main_is_outdated = stage_update(clone)

    # Stop if main is current and no update PR is open. An open one is still
    # checked, because it can contain a rule that was withdrawn since then.
    open_pr = find_open_pr(clone, repo, app_slug)
    if not main_is_outdated and not open_pr:
        return Outcome.CURRENT

    # Use the branch of the open update PR, so the owner has one PR to merge.
    # Without an open one, use a branch named after the playbook commit.
    branch = open_pr.branch if open_pr else f'{BRANCH_START}{commit[:7]}'

    # If the branch is on GitHub, switch to it and update the files there. It
    # can be there without a PR, if a run failed between push and PR.
    branch_exists = run_command(
        clone, 'git', 'branch', '--remotes', '--list', f'origin/{branch}'
    )
    has_changes = True
    if branch_exists:
        run_command(clone, 'git', 'reset', '--hard')
        run_command(clone, 'git', 'switch', branch)
        has_changes = stage_update(clone)
    else:
        run_command(clone, 'git', 'switch', '--create', branch)
    if has_changes:
        run_command(clone, 'git', 'commit', '--message', PR_TITLE)
        run_command(clone, 'git', 'push', 'origin', branch)

    # Update the file list in the description of the open PR, or open a PR.
    pulls_path = f'/repos/{repo.full_name}/pulls'
    description = f'body={write_description(clone, commit)}'
    if open_pr:
        if not has_changes:
            return Outcome.CURRENT
        run_command(
            clone, 'gh', 'api', '--method', 'PATCH',
            f'{pulls_path}/{open_pr.number}', '--raw-field', description,
        )  # fmt: skip
        return Outcome.EXTENDED
    run_command(
        clone, 'gh', 'api', '--method', 'POST', pulls_path,
        '--raw-field', f'title={PR_TITLE}', '--raw-field', f'head={branch}',
        '--raw-field', 'base=main', '--raw-field', description,
    )  # fmt: skip
    return Outcome.OPENED


def run_update_project() -> None:
    """Update the copies in the project given on the command line."""
    parser = argparse.ArgumentParser(description=update_project.__doc__)
    parser.add_argument('project_folder', type=Path)
    project_folder: Path = parser.parse_args().project_folder.resolve()
    if not (project_folder / '.git').exists():
        parser.error(f'{project_folder} is not the root of a git repo')
    uncommitted_changes = run_command(
        project_folder, 'git', 'status', '--porcelain', '--', *UPDATED_PATHS
    )
    if uncommitted_changes:
        parser.error(f'commit these changes first:\n{uncommitted_changes}')
    changed_files = update_project(project_folder)
    print_changes(project_folder, changed_files)


def run_update_repos() -> None:
    """Open or extend an update PR in every repo with outdated files."""
    parser = argparse.ArgumentParser(description=run_update_repos.__doc__)
    # Offer --help and reject unknown options.
    parser.parse_args()

    # Read the name of our GitHub App, which the GitHub workflow passes in.
    # The app is the author of every update PR, so its name is used to find
    # an update PR that is still open.
    app_slug = os.environ['PLAYBOOK_APP_SLUG']

    # Get the ID of the latest commit in this repo. It becomes part of the
    # branch name, and the PR links to it to show where the change comes from.
    commit = run_command(GLOBAL_FOLDER, 'git', 'rev-parse', 'HEAD').strip()

    # Ask GitHub for the list of repos to update. The owner defines it on
    # GitHub, by selecting repos in the settings of the GitHub App.
    repos = list_repos(GLOBAL_FOLDER)

    # Update one repo after the other, and count what happened to each.
    outcomes: Counter[Outcome] = Counter()
    for repo in repos:
        # Clone the repo to a temporary folder, deleted after its update.
        with tempfile.TemporaryDirectory() as folder:
            # Compare the copied files in the repo's .claude/ folder and its PR
            # template with their originals in global/ here. If one differs, is
            # missing or has no original anymore, open a PR or add a commit to
            # the open one.
            try:
                outcome = update_repo(repo, app_slug, commit, Path(folder))
            # If a repo fails, count it and go on with the next one. The error
            # isn't printed, because the log is public and the error can
            # contain the name of a private repo.
            except Exception:
                outcome = Outcome.FAILED
        outcomes[outcome] += 1

    # Print how many repos were checked, got a PR, got a commit or failed.
    # With a failed repo, end with an error, so GitHub shows the run in red.
    print(
        f'{len(repos)} repos checked, {outcomes[Outcome.OPENED]} PRs opened, '
        f'{outcomes[Outcome.EXTENDED]} extended, '
        f'{outcomes[Outcome.FAILED]} failed'
    )
    if outcomes[Outcome.FAILED]:
        sys.exit(1)
