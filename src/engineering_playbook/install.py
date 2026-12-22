"""Command that installs the global files in ~/.claude."""

import argparse
import shutil
from datetime import datetime
from pathlib import Path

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
    """Copy every global file to ~/.claude, where Claude Code reads it.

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


def name_backup_folder(home_folder: Path) -> Path:
    """Choose the folder for the old versions of the files of one run.

    Args:
        home_folder: The folder that the files are installed in.

    Returns:
        A folder named after the current time, which isn't created yet.
    """
    timestamp = datetime.now().strftime('%Y-%m-%d-%H%M%S')
    backup_folder = home_folder / 'backups' / f'playbook-{timestamp}'
    return backup_folder


def delete_old_backups(backup_folder: Path) -> None:
    """Delete the backups of earlier runs, if this run wrote one.

    Args:
        backup_folder: The backup of this run, which is kept.
    """
    if not backup_folder.exists():
        return
    for folder in backup_folder.parent.glob('playbook-*'):
        if folder.is_dir() and folder != backup_folder:
            shutil.rmtree(folder)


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
    """Install the global files in ~/.claude."""
    parser = argparse.ArgumentParser(description=install_global.__doc__)
    # Offer --help and reject unknown options.
    parser.parse_args()

    # Each run has its own backup folder in ~/.claude/backups. A file that
    # differs from its original is saved there before it's overwritten, so
    # an edit made in ~/.claude can be restored by copying it back.
    backup_folder = name_backup_folder(HOME_FOLDER)

    # Copy the global files. A changed file is one that was missing in
    # ~/.claude or had another text or other permissions than its original.
    changed_files = install_global(HOME_FOLDER, backup_folder)

    # Keep only the newest backup. Without a new one, the last one stays.
    delete_old_backups(backup_folder)

    # List the changed files. The backup folder exists only if a file was
    # overwritten.
    print_changes(HOME_FOLDER, changed_files)
    if backup_folder.exists():
        print(f'The old versions are in {backup_folder}')
