"""The update of ~/.claude and the open repo when a session starts.

It runs with the Python of macOS, version 3.9, so newer syntax fails here.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from engineering_playbook.install import (
    GLOBAL_FOLDER,
    HOME_FOLDER,
    delete_old_backups,
    install_global,
    name_backup_folder,
)

# The GitHub organization that owns our repos. Only its repos are updated.
ORGANIZATION = 'SolantisAIApp'

# How the branch name of every update PR starts. update.py creates the
# branches with it, and find_update_pr finds an open update PR by it.
BRANCH_START = 'chore/update-playbook-'

# The clone of the playbook in ~/.claude/playbook, which this code runs from.
PLAYBOOK_CLONE = GLOBAL_FOLDER.parent

# A git ref in that clone. It points to the playbook commit whose files were
# last copied to ~/.claude.
INSTALLED_COMMIT = 'refs/playbook/installed'

# Git's full names for the local branch main, and for main on GitHub as of the
# last fetch. The full name can't be confused with a tag called main.
LOCAL_MAIN = 'refs/heads/main'
UPSTREAM_MAIN = 'refs/remotes/origin/main'

# After how many seconds a request to GitHub is stopped. The hook makes up to
# three, and its timeout in ~/.claude/settings.json is 30 seconds.
GITHUB_SECONDS = 8

# How the remote address of one of our repos can start, for HTTPS and SSH.
REPO_ADDRESSES = (
    f'https://github.com/{ORGANIZATION}/',
    f'git@github.com:{ORGANIZATION}/',
    f'ssh://git@github.com/{ORGANIZATION}/',
)


def run_command(folder: Path, *command: str, seconds: int | None = None) -> str:
    """Run a command that can't ask the owner for a password.

    Args:
        folder: The folder to run it in.
        command: The program and its arguments.
        seconds: After how long it's stopped, or nothing for no limit.

    Returns:
        What the command printed.
    """
    result = subprocess.run(
        command,
        cwd=folder,
        env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=True,
        timeout=seconds,
        # Without a terminal, ssh can't ask for a passphrase either.
        start_new_session=True,
    )
    return result.stdout


def count_items(number: int, item: str) -> str:
    """Write a number with its noun, in the singular or the plural.

    Args:
        number: How many there are.
        item: The noun in the singular.

    Returns:
        The number and the noun, such as "2 files".
    """
    text = f'{number} {item}' if number == 1 else f'{number} {item}s'
    return text


def describe_error(error: Exception) -> str:
    """Write the reason of an error on one line.

    Args:
        error: The error, such as one of a failed git command.

    Returns:
        What the command printed as its error, or the text of other errors.
    """
    text = str(error)
    if isinstance(error, subprocess.CalledProcessError) and error.stderr:
        text = error.stderr
    reason = ' '.join(text.split())
    return reason


def move_deleted_files(home_folder: Path, backup_folder: Path) -> list[Path]:
    """Move files that were deleted in the playbook to the backup.

    Args:
        home_folder: The folder the playbook is installed in.
        backup_folder: Where the deleted files are kept.

    Returns:
        The moved files, relative to the folder.
    """
    # Read the playbook commit that was installed last. On the first run it
    # doesn't exist, so there is nothing to compare and no file is moved.
    installed_commit = run_command(
        PLAYBOOK_CLONE, 'git', 'for-each-ref', INSTALLED_COMMIT
    )
    if not installed_commit:
        return []

    # List the files in global/ that were deleted between that commit and the
    # current one. Only these leave ~/.claude, so the owner's own files stay.
    deleted_paths = run_command(
        PLAYBOOK_CLONE, 'git', 'diff', '--name-only', '--no-renames',
        '--diff-filter=D', '-z', INSTALLED_COMMIT, 'HEAD', '--',
        GLOBAL_FOLDER.name,
    )  # fmt: skip

    # Move each of them from ~/.claude to the backup folder, because the owner
    # may have edited the installed file.
    moved_files: list[Path] = []
    for path in deleted_paths.split('\0')[:-1]:
        file_path = Path(path).relative_to(GLOBAL_FOLDER.name)
        installed = home_folder / file_path
        if not installed.is_file():
            continue
        backup = backup_folder / file_path
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(installed), str(backup))
        moved_files.append(file_path)
    return moved_files


def update_home(home_folder: Path) -> str:
    """Bring the installed playbook files up to date.

    Args:
        home_folder: The folder the playbook is installed in.

    Returns:
        A sentence that says what changed.
    """
    # Make ~/.claude match global/ in the clone. Old versions of deleted and
    # overwritten files go to one new backup folder, and older ones are deleted.
    backup_folder = name_backup_folder(home_folder)
    deleted_files = move_deleted_files(home_folder, backup_folder)
    changed_files = install_global(home_folder, backup_folder)
    delete_old_backups(backup_folder)

    # Save the current commit as the installed one, after all files are done.
    # If a line above fails, the next session compares with the old commit.
    run_command(PLAYBOOK_CLONE, 'git', 'update-ref', INSTALLED_COMMIT, 'HEAD')

    updated = f'{count_items(len(changed_files), "file")} updated'
    if deleted_files:
        sentence = f'{updated} and {len(deleted_files)} deleted in ~/.claude.'
    elif changed_files:
        sentence = f'{updated} in ~/.claude.'
    else:
        sentence = '~/.claude is current.'
    return sentence


def update_main(repo: Path) -> str:
    """Move the local main of a repo forward to its upstream.

    An open feature branch and commits that aren't upstream stay as they are.

    Args:
        repo: The root folder of the repo.

    Returns:
        A text that says what changed, or why nothing did.
    """
    # Download the commits of main from GitHub. This changes only origin/main,
    # not the local main and not the files.
    try:
        run_command(
            repo, 'git', 'fetch', '--quiet', 'origin',
            f'+{LOCAL_MAIN}:{UPSTREAM_MAIN}', seconds=GITHUB_SECONDS,
        )  # fmt: skip
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return 'not updated. Run git fetch to see why.'
    if not run_command(repo, 'git', 'for-each-ref', LOCAL_MAIN):
        return 'not updated, there is no local main.'

    branch = run_command(repo, 'git', 'branch', '--show-current').strip()
    main_name = 'main' if branch == 'main' else 'local main'

    # Count the commits that only the local main has and those that only
    # origin/main has. If the local main has its own, updating it would need a
    # merge or a reset. That's the owner's decision, so nothing changes.
    counts = run_command(
        repo, 'git', 'rev-list', '--left-right', '--count',
        f'{LOCAL_MAIN}...{UPSTREAM_MAIN}',
    )  # fmt: skip
    own_commits, missing_commits = (int(count) for count in counts.split())
    if own_commits:
        own_text = count_items(own_commits, 'commit')
        return f'{main_name} is unchanged, it has {own_text} not on GitHub.'
    if not missing_commits:
        return f'{main_name} is current.'

    missing_text = count_items(missing_commits, 'commit')
    if branch == 'main':
        # The branch main is open, so git updates its files too. By default,
        # git merge overwrites files that .gitignore lists, such as local
        # plans. With --no-overwrite-ignore it stops with an error instead.
        command = ['merge', '--ff-only', '--no-overwrite-ignore']
        command.append(UPSTREAM_MAIN)
        kept_text = ''
    else:
        # A feature branch is open. Move only the local main to origin/main.
        # The feature branch isn't merged, because that can cause conflicts.
        # Git refuses if main is open in another worktree.
        command = ['fetch', '.', f'{UPSTREAM_MAIN}:{LOCAL_MAIN}']
        open_name = f'Your branch {branch}' if branch else 'The open commit'
        kept_text = f' {open_name} is unchanged.'
    try:
        run_command(repo, 'git', *command)
    except subprocess.CalledProcessError as error:
        reason = describe_error(error)
        return f'{main_name} is {missing_text} behind. Git says: {reason}'
    return f'{main_name} updated, {missing_text}.{kept_text}'


def find_update_pr(repo: Path, repo_name: str) -> str:
    """Look for an update PR that waits for the owner's merge.

    Args:
        repo: The folder to run the request in.
        repo_name: The name of the repo on GitHub.

    Returns:
        A text with the link of the PR, or an empty text without one.
    """
    # Get the repo's open PRs from the GitHub API. The gh command sends the
    # request with the owner's login. It fails if gh is missing or logged out.
    path = f'/repos/{ORGANIZATION}/{repo_name}/pulls?state=open&per_page=100'
    try:
        answer = run_command(
            repo, 'gh', 'api', '--paginate', '--slurp', path,
            seconds=GITHUB_SECONDS,
        )  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return " Open update PRs couldn't be checked with gh."

    # Find the PR that the GitHub App solantis-playbook-updates opened. GitHub
    # ends the login of every app with [bot], and the branch name says that
    # the PR updates the playbook files.
    for page in json.loads(answer):
        for pull in page:
            is_from_app = pull['user']['login'].endswith('[bot]')
            if is_from_app and pull['head']['ref'].startswith(BRANCH_START):
                return f' Open update PR: {pull["html_url"]}'
    return ''


def update_open_repo(session_folder: Path) -> str:
    """Update the repo of the session if it belongs to the organization.

    Args:
        session_folder: The folder the session was started in.

    Returns:
        A text that says what changed, or an empty text for other folders.
    """
    # Get the root folder of the repo and the address of its remote origin.
    # Git fails if the folder isn't in a repo or the repo has no origin. Then
    # there is nothing to update.
    try:
        root = run_command(
            session_folder, 'git', 'rev-parse', '--show-toplevel'
        )
        repo = Path(root.rstrip('\n'))
        address = run_command(
            repo, 'git', 'config', '--get', 'remote.origin.url'
        ).strip()
    except subprocess.CalledProcessError:
        return ''

    # Update the repo only if the address belongs to our organization. Any
    # other repo stays unchanged, and the line doesn't mention it.
    for start in REPO_ADDRESSES:
        if address.startswith(start):
            repo_name = address[len(start) :].rstrip('/')
            repo_name = repo_name.removesuffix('.git')
            main_text = update_main(repo)
            pr_text = find_update_pr(repo, repo_name)
            return f' {repo_name}: {main_text}{pr_text}'
    return ''


def run_session_start() -> None:
    """Update ~/.claude and the open repo, and show the owner one line."""
    # Read the session's working directory from the field "cwd" of the JSON
    # that the claude CLI writes to the standard input of its SessionStart hook,
    # update-at-session-start.sh. That script starts this code with that input.
    session_folder = Path(json.load(sys.stdin)['cwd'])

    # Copy the merged playbook files to ~/.claude. This comes first, because
    # Claude reads them in every project. An error goes into the line, so the
    # session still starts and the owner sees what failed.
    try:
        home_text = update_home(HOME_FOLDER)
    except Exception as error:
        home_text = f'~/.claude not updated: {describe_error(error)}'

    # Update the local main of the repo in the working directory. Its errors
    # are caught separately, so the line still says what changed in ~/.claude.
    try:
        repo_text = update_open_repo(session_folder)
    except Exception as error:
        repo_text = f' The open repo failed: {describe_error(error)}'

    # Print the line as JSON. The claude CLI shows the field "systemMessage" in
    # the terminal and doesn't send it to the model.
    print(json.dumps({'systemMessage': f'Playbook: {home_text}{repo_text}'}))


if __name__ == '__main__':
    run_session_start()
