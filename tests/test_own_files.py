"""Acceptance test of the playbook's own rules, reviewer, list and template."""

from pathlib import Path

from engineering_playbook.install import GLOBAL_FOLDER
from engineering_playbook.update import add_origin_note, write_command_list

PLAYBOOK_FOLDER = Path(__file__).parents[1]
CLAUDE_FOLDER = PLAYBOOK_FOLDER / '.claude'
FIX = 'Run "poetry run update-project ." and commit the changes.'


def test_the_playbook_uses_its_own_current_files() -> None:
    expected_links = {'rules/global/how-we-work.md': 'CLAUDE.md'}
    for original in GLOBAL_FOLDER.glob('rules/*.md'):
        expected_links[f'rules/global/{original.name}'] = (
            f'rules/{original.name}'
        )
    for original in GLOBAL_FOLDER.glob('agents/*.md'):
        expected_links[f'agents/{original.name}'] = f'agents/{original.name}'

    own_files = [
        *(CLAUDE_FOLDER / 'rules/global').iterdir(),
        *(CLAUDE_FOLDER / 'agents').iterdir(),
    ]
    links = {
        file.relative_to(CLAUDE_FOLDER).as_posix(): (
            file.resolve().relative_to(GLOBAL_FOLDER).as_posix()
        )
        for file in own_files
        if file.is_symlink()
    }
    copies = [str(file) for file in own_files if not file.is_symlink()]
    assert copies == [], f'These files are no links. {FIX}'
    assert links == expected_links, FIX

    readme = (PLAYBOOK_FOLDER / 'README.md').read_text(encoding='utf-8')
    assert readme == write_command_list(readme), FIX

    template = PLAYBOOK_FOLDER / '.github/pull_request_template.md'
    original = GLOBAL_FOLDER / 'templates/pull_request_template.md'
    template_text = template.read_text(encoding='utf-8')
    assert template_text == add_origin_note(original), FIX
