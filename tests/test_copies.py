"""Acceptance tests of the commands that copy the global files."""

import os
from pathlib import Path

from engineering_playbook.copies import (
    GLOBAL_FOLDER,
    install_global,
    update_project,
)


def test_install_global_copies_every_file_and_backs_up_changed_ones(
    tmp_path: Path,
) -> None:
    home_folder = tmp_path / '.claude'
    backup_folder = tmp_path / 'backup'
    home_folder.mkdir()
    (home_folder / 'CLAUDE.md').write_text('edited on this Mac\n')
    (home_folder / 'settings.json').write_text('{}\n')

    changed_files = install_global(home_folder, backup_folder)
    files_changed_again = install_global(home_folder, backup_folder)

    original_files = [
        path.relative_to(GLOBAL_FOLDER)
        for path in GLOBAL_FOLDER.rglob('*')
        if path.is_file()
    ]
    assert sorted(changed_files) == sorted(original_files)
    for file_path in original_files:
        installed_bytes = (home_folder / file_path).read_bytes()
        assert installed_bytes == (GLOBAL_FOLDER / file_path).read_bytes()
    assert (backup_folder / 'CLAUDE.md').read_text() == 'edited on this Mac\n'
    assert (home_folder / 'settings.json').read_text() == '{}\n'
    assert files_changed_again == []


def test_update_project_copies_the_rules_with_a_note_and_keeps_its_own_files(
    tmp_path: Path,
) -> None:
    claude_folder = tmp_path / '.claude'
    (claude_folder / 'rules/global').mkdir(parents=True)
    (claude_folder / 'rules/global/retired.md').write_text('old rule\n')
    (claude_folder / 'rules/workflows.md').write_text('project rule\n')
    (claude_folder / 'shared').mkdir()
    (claude_folder / 'shared/llm-apps.md').write_text('old copy\n')
    (claude_folder / 'hooks').mkdir()
    (claude_folder / 'hooks/guard-bash.sh').write_text('old copy\n')

    update_project(tmp_path)
    files_changed_again = update_project(tmp_path)

    copied_files = sorted(
        path.relative_to(claude_folder).as_posix()
        for path in claude_folder.rglob('*')
        if path.is_file()
    )
    guard_hook = claude_folder / 'hooks/guard-bash.sh'
    python_rule = (claude_folder / 'rules/global/python.md').read_text()
    main_rules = (claude_folder / 'rules/global/how-we-work.md').read_text()
    assert copied_files == [
        'agents/reviewer.md',
        'hooks/guard-bash.sh',
        'rules/global/code-style.md',
        'rules/global/frontend.md',
        'rules/global/how-we-work.md',
        'rules/global/prompts.md',
        'rules/global/python.md',
        'rules/global/testing.md',
        'rules/workflows.md',
        'shared/llm-apps.md',
    ]
    assert python_rule.startswith(
        '---\npaths:\n  - "**/*.py"\n---\n'
        '<!-- Copied from global/rules/python.md in '
        'solantis-engineering-playbook. Change it there, not here. -->\n'
    )
    assert guard_hook.read_text().startswith(
        '#!/bin/bash\n# Copied from global/hooks/guard-bash.sh in '
        'solantis-engineering-playbook. Change it there, not here.\n'
    )
    assert os.access(guard_hook, os.X_OK)
    assert main_rules.startswith(
        '<!-- Copied from global/CLAUDE.md in '
        'solantis-engineering-playbook. Change it there, not here. -->\n'
        '# How we work\n'
    )
    assert files_changed_again == []
