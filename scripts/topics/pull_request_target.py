"""Topic: does the repo avoid the pull_request_target event in its GitHub workflows?

Its detection text, in pull_request_target.md, is written for the whole Jupyter community: it explains the risk and
what to do, with links.
"""

from pathlib import PurePosixPath

from topics import DONE, MISSING, NOT_APPLICABLE, PARTIAL, Result, Topic, markdown


def check(repo: dict, scan: dict) -> Result:
    workflows = scan[repo["full_name"]]["workflows"]
    if not workflows["count"]:
        return Result(NOT_APPLICABLE, "No GitHub workflows.")
    reviewed = workflows["pull_request_target"]  # workflow -> whether a zizmor comment marks it as reviewed
    if not reviewed:
        return Result(DONE, "No workflow runs on pull_request_target.")
    disabled = set(workflows.get("disabled", []))  # missing from scans made before step 2 asked GitHub
    allowed = set(workflows.get("allowed", []))  # missing when GitHub did not show the repo's event policies
    unmarked = sorted(path for path, ok in reviewed.items() if not ok and path not in disabled)
    off = sorted(path for path in reviewed if path in disabled)
    disabled_reason = [f"{names(off)} {'is' if len(off) == 1 else 'are'} disabled."] if off else []
    if not unmarked:
        on = sorted(path for path in reviewed if path not in disabled)
        on_allowed = [path for path in on if path in allowed]
        on_blocked = [path for path in on if path not in allowed]
        reasons = []
        if on_allowed:
            one = len(on_allowed) == 1
            reasons.append(
                f"{names(on_allowed)} {'has' if one else 'have'} a zizmor ignore comment, and an event policy allows"
                f" {'it' if one else 'them'}."
            )
        if on_blocked:
            one = len(on_blocked) == 1
            reasons.append(
                f"{names(on_blocked)} {'has' if one else 'have'} a zizmor ignore comment, but no event policy allows"
                f" {'it' if one else 'them'}."
            )
        status = PARTIAL if on_blocked or off else DONE
        return Result(status, " ".join(reasons + disabled_reason), evidence=sorted(reviewed))
    workflow = "enabled workflow uses" if len(unmarked) == 1 else "enabled workflows use"
    reason = f"{len(unmarked)} {workflow} pull_request_target without a zizmor ignore comment."
    # The disabled ones should be deleted, so they are listed with the ones to fix.
    return Result(MISSING, " ".join([reason, *disabled_reason]), evidence=sorted(unmarked + off))


def names(paths: list[str]) -> str:
    names = [PurePosixPath(path).name for path in paths]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


TOPIC = Topic(
    id="pull-request-target",
    title="pull_request_target",
    question=(
        "Do the repository's GitHub workflows avoid the pull_request_target event, or use it only when reviewed and"
        " allowed by an event policy?"
    ),
    detection=markdown(__file__),
    meanings={
        DONE: (
            "None of its workflows runs on `pull_request_target`, or each one that does is marked as reviewed with a"
            " zizmor ignore comment and allowed by an active event policy."
        ),
        PARTIAL: (
            "Its workflows that run on `pull_request_target` are all disabled or marked as reviewed with a zizmor"
            " ignore comment, but some enabled ones have no event policy that allows the event, or some are disabled"
            " and should be deleted."
        ),
        MISSING: (
            "At least one of its enabled workflows runs on `pull_request_target` and does not have a zizmor ignore"
            " comment. Any disabled ones should be deleted."
        ),
        NOT_APPLICABLE: "The repository has no GitHub workflows.",
    },
    check=check,
    org_link=("policy insights", "https://github.com/organizations/{org}/settings/actions/rules/insights"),
)
