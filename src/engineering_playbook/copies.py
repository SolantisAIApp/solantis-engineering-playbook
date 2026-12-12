"""Commands that copy the global files to a computer and into projects."""

import argparse
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

REPO_NAME = 'solantis-engineering-playbook'
GLOBAL_FOLDER = Path(__file__).parents[2] / 'global'
HOME_FOLDER = Path.home() / '.claude'


def has_same_mode(copy: Path, original: Path) -> bool:
    """Check that a copy can be read, written and run like its original.

    Args:
        copy: The copied file.
        original: The global file it was copied from.

    Returns:
        Whether both files have the same permissions.
    """
    same_mode = copy.stat().st_mode == original.stat().st_mode
    return same_mode


def install_global(home_folder: Path, backup_folder: Path) -> list[Path]:
    """Copy every global file to the folder Claude reads on a computer.

    Files that exist only in that folder stay as they are.

    Args:
        home_folder: The folder to copy to.
        backup_folder: Where the old version of each changed file is kept.

    Returns:
        The files that were new or different, relative to the folder.
    """
    changed_files: list[Path] = []
    for original in sorted(GLOBAL_FOLDER.rglob('*')):
        if not original.is_file() or original.name == '.DS_Store':
            continue
        file_path = original.relative_to(GLOBAL_FOLDER)
        installed = home_folder / file_path
        if installed.exists():
            same_content = installed.read_bytes() == original.read_bytes()
            if same_content and has_same_mode(installed, original):
                continue
            backup = backup_folder / file_path
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(installed, backup)
        installed.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, installed)
        changed_files.append(file_path)
    return changed_files


def select_project_files(claude_folder: Path) -> dict[Path, Path]:
    """Choose which global files a project needs.

    Every project gets the main rules, the rule files and the agents. It gets
    the hooks and the shared files only where it already has a copy.

    Args:
        claude_folder: The project's folder with its Claude settings.

    Returns:
        The path of each copy in that folder, with its original file.
    """
    copies = {Path('rules/global/how-we-work.md'): GLOBAL_FOLDER / 'CLAUDE.md'}
    for original in sorted(GLOBAL_FOLDER.glob('rules/*.md')):
        copies[Path('rules/global') / original.name] = original
    for original in sorted(GLOBAL_FOLDER.glob('agents/*.md')):
        copies[Path('agents') / original.name] = original
    for pattern in ('hooks/*.sh', 'shared/*.md'):
        for original in sorted(GLOBAL_FOLDER.glob(pattern)):
            file_path = original.relative_to(GLOBAL_FOLDER)
            if (claude_folder / file_path).exists():
                copies[file_path] = original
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


def update_project(project_folder: Path) -> list[Path]:
    """Update a project's copies of the global files.

    Args:
        project_folder: The root folder of the project.

    Returns:
        The files that were added, changed or removed, relative to the
        project's folder with its Claude settings.
    """
    claude_folder = project_folder / '.claude'
    copies = select_project_files(claude_folder)
    changed_files: list[Path] = []
    for file_path, original in copies.items():
        target = claude_folder / file_path
        text = add_origin_note(original)
        if target.exists():
            same_content = target.read_text(encoding='utf-8') == text
            if same_content and has_same_mode(target, original):
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        shutil.copymode(original, target)
        changed_files.append(file_path)
    for target in sorted((claude_folder / 'rules/global').glob('*.md')):
        file_path = target.relative_to(claude_folder)
        if file_path not in copies:
            target.unlink()
            changed_files.append(file_path)
    return changed_files


def print_changes(folder: Path, changed_files: list[Path]) -> None:
    """Print which files were changed.

    Args:
        folder: The folder that holds the files.
        changed_files: The changed files, relative to the folder.
    """
    print(f'{len(changed_files)} files changed in {folder}')
    for file_path in changed_files:
        print(f'  {file_path}')


def run_install_global() -> None:
    """Install the global files on this computer."""
    parser = argparse.ArgumentParser(description=install_global.__doc__)
    parser.parse_args()
    timestamp = datetime.now().strftime('%Y-%m-%d-%H%M%S')
    backup_folder = HOME_FOLDER / 'backups' / f'playbook-{timestamp}'
    changed_files = install_global(HOME_FOLDER, backup_folder)
    print_changes(HOME_FOLDER, changed_files)
    if backup_folder.exists():
        print(f'The old versions are in {backup_folder}')


def run_update_project() -> None:
    """Update the copies in the project given on the command line."""
    parser = argparse.ArgumentParser(description=update_project.__doc__)
    parser.add_argument('project_folder', type=Path)
    project_folder: Path = parser.parse_args().project_folder.resolve()
    if not (project_folder / '.git').exists():
        parser.error(f'{project_folder} is not the root of a git repo')
    git_status = subprocess.run(
        ['git', 'status', '--porcelain', '--', '.claude'],
        cwd=project_folder,
        capture_output=True,
        text=True,
        check=True,
    )
    if git_status.stdout:
        parser.error(f'commit these changes first:\n{git_status.stdout}')
    changed_files = update_project(project_folder)
    print_changes(project_folder / '.claude', changed_files)
