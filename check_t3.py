import re
import sys
from pathlib import Path

TOOLS = set(
    """
ci_logs ci_rerun delegate_task delete_scheduled_task html_preview html_render link_pull_request
orchestrator_capabilities pull_request_create pull_request_merge pull_request_read pull_request_respond
request_secret schedule_task t3_environment_links t3_thread_launch t3_thread_list t3_thread_read
t3_thread_search t3_thread_send task_cancel task_status unwatch_pull_request watch_pull_request
""".split()
)


def check_t3(root):
    root = root / "apps/server/src/mcp/toolkits"
    source = "\n".join(
        (root / kit / "tools.ts").read_text()
        for kit in ("orchestrator", "pullRequests", "html", "thread", "project")
    )
    names = set(re.findall(r'Tool\.make\(\s*"([a-z0-9_]+)"', source))
    if re.search(r"\bhtml_render:\s*McpToolAccess\.", (root / "html/handlers.ts").read_text()):
        names.add("html_render")
    if missing := TOOLS - names:
        raise ValueError(f"Missing T3 declarations: {sorted(missing)}")
    merge = source.split('Tool.make("pull_request_merge"', 1)[1].split("Tool.make(", 1)[0]
    if "expectedHeadSha: TrimmedNonEmptyString" not in merge:
        raise ValueError("Review T3 merge contract")


if __name__ == "__main__":
    check_t3(Path(sys.argv[1]))
