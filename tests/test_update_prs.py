"""Acceptance test of the command that opens the update PRs."""

from pathlib import Path

from imitated_github import ImitatedGithub, run_git

from engineering_playbook.update import update_project

MAIN_RULES = '.claude/rules/global/how-we-work.md'
PROJECT_RULE = '.claude/rules/workflows.md'
OUTDATED_RULES = (
    '<!-- Copied from global/CLAUDE.md in solantis-engineering-playbook. '
    'Change it there, not here. -->\n# Old rules\n'
)


# The inputs are generated, because a test must not open real PRs.
def test_a_rule_change_opens_one_pr_per_outdated_repo_and_extends_it(
    tmp_path: Path,
) -> None:
    github = ImitatedGithub(tmp_path / 'imitated')
    names = ['repo-current', 'repo-outdated', 'repo-with-own-rule']
    bare_repos = {}
    for name in names:
        project_folder = tmp_path / name
        update_project(project_folder)
        if name != 'repo-current':
            (project_folder / MAIN_RULES).write_text(OUTDATED_RULES)
        if name == 'repo-with-own-rule':
            (project_folder / PROJECT_RULE).write_text('project rule\n')
        bare_repos[name] = github.add_repo(name, project_folder)

    first_run = github.run_update_repos()
    first_pulls = github.read_state()['pulls']
    playbook_rules = github.playbook / 'global/CLAUDE.md'
    playbook_rules.write_text(playbook_rules.read_text() + '\nA new rule.\n')
    github.commit(github.playbook)
    second_run = github.run_update_repos()
    second_pulls = github.read_state()['pulls']

    assert first_run.stdout == (
        '3 repos checked, 2 PRs opened, 0 extended, 0 failed\n'
    ), first_run.stderr
    assert second_run.stdout == (
        '3 repos checked, 1 PRs opened, 2 extended, 0 failed\n'
    ), second_run.stderr
    assert (first_run.returncode, second_run.returncode) == (0, 0)
    logs = [first_run.stdout, first_run.stderr]
    logs += [second_run.stdout, second_run.stderr]
    assert not [name for name in names for log in logs if name in log]

    assert [pull['repo'] for pull in first_pulls] == [
        'owner/repo-outdated',
        'owner/repo-with-own-rule',
    ]
    assert [pull['repo'] for pull in second_pulls] == [
        'owner/repo-outdated',
        'owner/repo-with-own-rule',
        'owner/repo-current',
    ]
    commit_counts = []
    for pull in second_pulls:
        assert pull['title'] == 'Update the playbook files'
        assert pull['base']['ref'] == 'main'
        assert MAIN_RULES in pull['body']
        bare_repo = bare_repos[pull['repo'].removeprefix('owner/')]
        branch = pull['head']['ref']
        commits = run_git(bare_repo, 'rev-list', f'main..{branch}')
        commit_counts.append(len(commits.splitlines()))
        changed = run_git(bare_repo, 'diff', '--name-only', f'main...{branch}')
        assert changed == f'{MAIN_RULES}\n'
        new_rules = run_git(bare_repo, 'show', f'{branch}:{MAIN_RULES}')
        assert new_rules.endswith(playbook_rules.read_text())
    assert commit_counts == [2, 2, 1]
    own_rule_repo = bare_repos['repo-with-own-rule']
    own_rule_branch = second_pulls[1]['head']['ref']
    own_rule = run_git(
        own_rule_repo, 'show', f'{own_rule_branch}:{PROJECT_RULE}'
    )
    assert own_rule == 'project rule\n'
