"""The order of the tasks: dependencies, cycles, and foundation before use."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from .delivery_findings import BrokenRule, DeliveryCode, Finding, Stopped
from .delivery_summary import Ids
from .delivery_tasks import SliceTasks, Task, read_slice_tasks

type Graph = Mapping[int, Sequence[int]]


@dataclass(frozen=True)
class TaskGraph:
    """What each known task depends on, across slices. None: cannot be read."""

    depends_on: Mapping[int, Ids | None]
    unread_slices: tuple[str, ...]  # they may hold more ids than are known

    def edges(self) -> dict[int, Ids]:
        """Dependencies between known tasks only."""
        return {
            task_id: tuple(dep for dep in depends_on or () if dep in self.depends_on)
            for task_id, depends_on in self.depends_on.items()
        }


def load_graph(tasks_root: Path, slice_id: str, own: SliceTasks) -> TaskGraph:
    """The graph around one slice. Other slices are read only when it needs them."""
    depends_on = dict(own.depends_on)
    unread = [slice_id] if own.lost_ids else []
    needed = {dep for deps in own.depends_on.values() for dep in deps or ()}
    if needed <= depends_on.keys():
        return TaskGraph(depends_on, tuple(unread))
    try:
        folders = sorted(path for path in tasks_root.iterdir() if path.is_dir())
    except OSError:
        return TaskGraph(depends_on, (*unread, tasks_root.name))
    for folder in folders:
        if folder.name == slice_id:
            continue
        other = read_slice_tasks(folder)
        if other.lost_ids:
            unread.append(folder.name)
        for task_id, deps in other.depends_on.items():
            depends_on.setdefault(task_id, deps)
    return TaskGraph(depends_on, tuple(unread))


def check_depends(tasks: Iterable[Task], graph: TaskGraph) -> Iterator[Finding]:
    for task in tasks:
        for dep in dict.fromkeys(graph.depends_on.get(task.id) or ()):
            if dep in graph.depends_on:
                continue
            if graph.unread_slices:
                where = ", ".join(graph.unread_slices)
                yield Stopped(
                    task.id,
                    f"depends_on {dep} is in no task that could be read, and the "
                    f"tasks of {where} could not all be read",
                )
            else:
                yield BrokenRule(
                    task.id,
                    DeliveryCode.UNKNOWN_DEPENDS,
                    f"depends_on {dep} has no file and no row under docs/rr/tasks/",
                )


def check_cycles(own_ids: Iterable[int], graph: TaskGraph) -> Iterator[Finding]:
    """One issue per group of tasks that wait for each other."""
    edges = graph.edges()
    own = set(own_ids)
    reachable = _reachable(edges, own)
    for task_id in sorted(reachable - own):
        if graph.depends_on[task_id] is None:
            yield Stopped(
                None,
                f"task {task_id} of another slice cannot be read, so a cycle "
                "through it would go unseen",
            )
    for group in _cycle_groups({node: edges[node] for node in reachable}):
        start = min(group & own or group)
        path = " -> ".join(str(node) for node in _way_back(edges, start))
        yield BrokenRule(
            start, DeliveryCode.DAG_CYCLE, f"depends_on goes in a circle: {path}"
        )


def check_foundation_order(
    tasks: Sequence[Task], graph: TaskGraph
) -> Iterator[BrokenRule]:
    """A foundation task comes before the tasks that use it.

    A part that only later tasks use may come after the first UI task. When no
    later task uses it, it is late, or a dependency was not declared.
    """
    rows = [task for task in tasks if task.row]
    users_of = _reversed(graph.edges())
    for position, task in enumerate(rows):
        if task.kind != "foundation" or task.is_started:
            continue
        users = _reachable(users_of, users_of[task.id])
        earlier = [other for other in rows[:position] if not other.is_started]
        early_users = [other.id for other in earlier if other.id in users]
        early_ui = [other.id for other in earlier if other.kind == "ui"]
        # Tasks without a row have no position: they count as later ones.
        later_users = users - {other.id for other in rows[: position + 1]}
        if early_users:
            message = f"comes after tasks that need it: {_joined(early_users)}"
        elif early_ui and not later_users:
            message = (
                f"comes after ui tasks {_joined(early_ui)}, and no later task depends "
                "on it: move it up, or declare which tasks use it"
            )
        else:
            continue
        yield BrokenRule(task.id, DeliveryCode.FOUNDATION_AFTER_UI, message)


def _joined(task_ids: Sequence[int]) -> str:
    return ", ".join(str(task_id) for task_id in task_ids)


def _reachable(graph: Graph, starts: Iterable[int]) -> set[int]:
    """The nodes that ``starts`` lead to, themselves included."""
    seen = set(starts)
    pending = list(seen)
    while pending:
        for node in graph[pending.pop()]:
            if node not in seen:
                seen.add(node)
                pending.append(node)
    return seen


def _reversed(graph: Graph) -> dict[int, list[int]]:
    result: dict[int, list[int]] = {node: [] for node in graph}
    for node, targets in graph.items():
        for target in targets:
            result[target].append(node)
    return result


def _postorder(graph: Graph) -> list[int]:
    """Depth-first, each node after everything it leads to first."""
    order: list[int] = []
    seen: set[int] = set()
    for root in sorted(graph):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(graph[root]))]
        while stack:
            node, targets = stack[-1]
            target = next((t for t in targets if t not in seen), None)
            if target is None:
                order.append(node)
                stack.pop()
            else:
                seen.add(target)
                stack.append((target, iter(graph[target])))
    return order


def _cycle_groups(graph: Graph) -> list[set[int]]:
    """Strongly connected groups with a cycle (Kosaraju, without recursion)."""
    sources = _reversed(graph)
    groups: list[set[int]] = []
    seen: set[int] = set()
    for root in reversed(_postorder(graph)):
        if root in seen:
            continue
        group = {root}
        pending = [root]
        while pending:
            for source in sources[pending.pop()]:
                if source not in seen and source not in group:
                    group.add(source)
                    pending.append(source)
        seen |= group
        if len(group) > 1 or root in graph[root]:
            groups.append(group)
    return groups


def _way_back(graph: Graph, start: int) -> list[int]:
    """The shortest path from ``start`` to itself; there must be one."""
    came_from: dict[int, int] = {}
    pending = deque([start])
    while start not in came_from:
        node = pending.popleft()
        for target in sorted(graph[node]):
            if target not in came_from:
                came_from[target] = node
                pending.append(target)
    path = [start]
    while len(path) == 1 or path[-1] != start:
        path.append(came_from[path[-1]])
    return path[::-1]
