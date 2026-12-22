"""Acceptance test of the list of slash commands in the playbook's README."""

import os
import subprocess
import sys
from pathlib import Path

from imitated_github import ImitatedGithub

FIRST_LINE = (
    '<!-- Slash commands, written by solantis-engineering-playbook. Updates '
    'replace everything down to the line "End of the slash commands". -->\n'
)
LAST_LINE = '<!-- End of the slash commands -->\n'
TEXT_BEFORE = '# Playbook\n\n## Before\n\nText before.\n\n'
TEXT_AFTER = '\n## After\n\nText after.\n'
DEMO_COMMAND = (
    '---\nname: demo\n'
    'description: Show a demo, locally or in staging. Use it in a test.\n'
    'argument-hint: "[local | staging] [what to show]"\n---\n\n'
    'description: This line is not a field.\n'
)
DEMO_LINE = (
    '- `/demo [local | staging] [what to show]`: Show a demo, locally or in '
    'staging.'
)
TEMPLATE_NOTE = (
    '<!-- Copied from global/templates/pull_request_template.md in '
    'solantis-engineering-playbook. Change it there, not here. -->\n'
)
README = 'README.md'
PR_TEMPLATE = '.github/pull_request_template.md'


def update_folder(playbook: Path, folder: Path) -> list[str]:
    """Run update_project from a copy of the playbook and list the changes."""
    code = (
        'import sys; from pathlib import Path; '
        'from engineering_playbook.update import update_project; '
        'print(*update_project(Path(sys.argv[1])), sep="\\n")'
    )
    result = subprocess.run(
        [sys.executable, '-c', code, str(folder)],
        env=os.environ | {'PYTHONPATH': str(playbook / 'src')},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    changed_files = result.stdout.split()
    return changed_files


# The inputs are generated, because a test must not write into a real repo.
def test_only_the_playbook_gets_the_list_and_its_other_text_stays(
    tmp_path: Path,
) -> None:
    playbook = ImitatedGithub(tmp_path / 'imitated').playbook
    demo_file = playbook / 'global/skills/demo/SKILL.md'
    demo_file.parent.mkdir()
    demo_file.write_text(DEMO_COMMAND)
    (playbook / README).write_text(
        f'{TEXT_BEFORE}{FIRST_LINE}outdated list\n{LAST_LINE}{TEXT_AFTER}'
    )
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    for project in (first, second):
        (project / '.github').mkdir(parents=True)
        (project / README).write_text('# Project\n')
    (first / PR_TEMPLATE).write_text(f'{TEMPLATE_NOTE}outdated text\n')
    (second / PR_TEMPLATE).write_text('own template\n')

    folders = [playbook, first, second]
    changed_files = [update_folder(playbook, folder) for folder in folders]
    readme = (playbook / README).read_text()
    files_changed_again = [
        update_folder(playbook, folder) for folder in folders
    ]

    list_start = f'{TEXT_BEFORE}{FIRST_LINE}## Slash commands\n\n'
    list_end = f'\n{LAST_LINE}{TEXT_AFTER}'
    assert readme.startswith(list_start), readme
    assert readme.endswith(list_end), readme
    command_lines = readme.removeprefix(list_start).removesuffix(list_end)
    names = [
        line.removeprefix('- `/').split('`')[0].split(' ')[0]
        for line in command_lines.splitlines()
    ]
    expected_names = sorted(
        path.name
        for path in (playbook / 'global/skills').iterdir()
        if path.is_dir()
    )
    assert names == expected_names, readme
    assert DEMO_LINE in command_lines.splitlines(), readme

    template = playbook / 'global/templates/pull_request_template.md'
    first_template = (first / PR_TEMPLATE).read_text()
    assert first_template == TEMPLATE_NOTE + template.read_text()
    assert (second / PR_TEMPLATE).read_text() == 'own template\n'
    for project in (first, second):
        assert (project / README).read_text() == '# Project\n'
    assert README in changed_files[0]
    assert PR_TEMPLATE in changed_files[1]
    assert files_changed_again == [[], [], []]
    assert (playbook / README).read_text() == readme
