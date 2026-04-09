from dataclasses import dataclass, field
from collections import deque
import asyncio
import re


@dataclass
class SimScenario:
    name: str
    inputs: list[str]
    expected_outcome: str = "transfer"


@dataclass
class ScenarioResult:
    scenario: SimScenario
    path_traversed: list[str]
    outcome: str
    passed: bool
    error: str | None = None


@dataclass
class SimulationReport:
    total: int
    passed: int
    failed: int
    dead_ends: list[str]
    broken_paths: list[dict]
    unreachable_nodes: list[str]
    score: float
    recommendations: list[str]


class SimulationEngine:
    TERMINAL_TYPES = {"transfer", "voicemail", "hangup"}

    def __init__(self, flow_config: dict):
        self.flow = flow_config
        self.node_map = {n["id"]: n for n in flow_config.get("nodes", [])}
        self.settings = flow_config.get("settings", {})

    def simulate_scenario(self, scenario: SimScenario) -> ScenarioResult:
        path: list[str] = []
        inputs = list(scenario.inputs)
        current = self.flow.get("entry_node")
        no_input_count = 0
        invalid_count = 0
        max_no_input = self.settings.get("no_input_max_retries", 3)
        max_invalid = self.settings.get("invalid_input_max_retries", 2)

        for _ in range(60):
            if not current:
                return ScenarioResult(scenario, path, "dead_end", False, "Null next_node")
            node = self.node_map.get(current)
            if not node:
                return ScenarioResult(scenario, path, "dead_end", False, f"Unknown node: {current}")

            path.append(current)
            node_type = node.get("type")

            if node_type in self.TERMINAL_TYPES:
                for t in node.get("transitions", []):
                    if t.get("action") == "end_ivr" or t.get("action") == "hangup":
                        return ScenarioResult(scenario, path, node_type, True)
                return ScenarioResult(scenario, path, node_type, True)

            transitions = node.get("transitions", [])
            next_node = None

            # Nodes with an "input" field require user interaction; others use always transitions
            requires_input = bool(node.get("input"))

            if not requires_input:
                # Non-interactive node: follow always/unconditional transition without consuming input
                for t in transitions:
                    if t.get("condition", "") == "always":
                        next_node = t.get("next_node")
                        break
                if not next_node and transitions:
                    next_node = transitions[0].get("next_node")
            else:
                current_input = inputs.pop(0) if inputs else "timeout"

                # Check max_retries_exceeded first — it's an escalation that overrides retry loops
                for t in transitions:
                    cond = t.get("condition", "")
                    if cond == "max_retries_exceeded" and (
                        no_input_count >= max_no_input or invalid_count >= max_invalid
                    ):
                        no_input_count = 0
                        invalid_count = 0
                        next_node = t.get("next_node")
                        break

                if not next_node:
                    # First pass: exact-match conditions (always, specific input)
                    for t in transitions:
                        cond = t.get("condition", "")
                        if cond == "always":
                            next_node = t.get("next_node")
                            break
                        m = re.match(r"input == '(.+)'", cond)
                        if m and m.group(1) == current_input:
                            no_input_count = 0
                            invalid_count = 0
                            next_node = t.get("next_node")
                            break

                    # Second pass: catch-all conditions (no_input, invalid_input)
                    if not next_node:
                        for t in transitions:
                            cond = t.get("condition", "")
                            if current_input == "timeout" and cond == "no_input":
                                no_input_count += 1
                                next_node = t.get("next_node")
                                break
                            if cond == "invalid_input" and current_input not in ["timeout"]:
                                invalid_count += 1
                                next_node = t.get("next_node")
                                break

            if not next_node:
                fb = self.flow.get("global_fallback", {}).get("on_max_retries_exceeded", {})
                if fb.get("action") == "transfer":
                    return ScenarioResult(scenario, path, "transfer", True)
                return ScenarioResult(
                    scenario, path, "dead_end", False,
                    f"No transition at '{current}'"
                )
            current = next_node

        return ScenarioResult(scenario, path, "max_depth_exceeded", False, "Exceeded 60 steps")

    def _generate_happy_path(self) -> SimScenario:
        path_inputs: list[str] = []
        current = self.flow.get("entry_node")
        visited: set[str] = set()
        for _ in range(30):
            if not current or current in visited:
                break
            visited.add(current)
            node = self.node_map.get(current, {})
            moved = False
            for t in node.get("transitions", []):
                cond = t.get("condition", "")
                m = re.match(r"input == '(\d+)'", cond)
                if m:
                    path_inputs.append(m.group(1))
                    current = t.get("next_node")
                    moved = True
                    break
                if cond == "always":
                    current = t.get("next_node")
                    moved = True
                    break
            if not moved:
                break
        return SimScenario(name="happy_path", inputs=path_inputs, expected_outcome="transfer")

    def _path_to_node(self, target: str) -> list[str]:
        start = self.flow.get("entry_node")
        q: deque = deque([(start, [])])
        visited: set[str] = set()
        while q:
            node_id, inputs_so_far = q.popleft()
            if node_id == target:
                return inputs_so_far
            if node_id in visited:
                continue
            visited.add(node_id)
            node = self.node_map.get(node_id, {})
            for t in node.get("transitions", []):
                m = re.match(r"input == '(\d+)'", t.get("condition", ""))
                next_node = t.get("next_node")
                if next_node:
                    q.append((next_node, inputs_so_far + ([m.group(1)] if m else [])))
        return []

    def auto_generate_scenarios(self, count: int = 20) -> list[SimScenario]:
        scenarios: list[SimScenario] = [self._generate_happy_path()]
        interactive_nodes = [n for n in self.node_map.values() if n.get("input")]
        for node in interactive_nodes:
            scenarios.append(SimScenario(
                name=f"timeout_at_{node['id']}",
                inputs=self._path_to_node(node["id"]) + ["timeout"] * 4,
                expected_outcome="transfer",
            ))
            scenarios.append(SimScenario(
                name=f"invalid_at_{node['id']}",
                inputs=self._path_to_node(node["id"]) + ["9"] * 4,
                expected_outcome="transfer",
            ))
        # Pad with variations until we reach the requested count
        i = 0
        base_pool = list(scenarios)
        while len(scenarios) < count and base_pool:
            base = base_pool[i % len(base_pool)]
            scenarios.append(SimScenario(
                name=f"{base.name}_variant_{i}",
                inputs=base.inputs[:],
                expected_outcome=base.expected_outcome,
            ))
            i += 1
        return scenarios[:count]

    async def run(
        self,
        custom_scenarios: list[SimScenario] | None = None,
        auto_count: int = 20,
    ) -> SimulationReport:
        scenarios = list(custom_scenarios or []) + self.auto_generate_scenarios(auto_count)
        loop = asyncio.get_running_loop()
        results: list[ScenarioResult] = await asyncio.gather(*[
            loop.run_in_executor(None, self.simulate_scenario, s)
            for s in scenarios
        ])

        passed_list = [r for r in results if r.passed]
        failed_list = [r for r in results if not r.passed]
        dead_ends = list({r.error for r in failed_list if r.outcome == "dead_end" and r.error})
        broken = [
            {"scenario": r.scenario.name, "path": r.path_traversed, "error": r.error}
            for r in failed_list
        ]
        all_visited = {node for r in results for node in r.path_traversed}
        unreachable = [n for n in self.node_map if n not in all_visited]

        pass_rate = len(passed_list) / max(len(results), 1)
        dead_end_ratio = len(dead_ends) / max(len(results), 1)
        coverage = len(all_visited) / max(len(self.node_map), 1)
        score = round(pass_rate * 0.6 + (1 - dead_end_ratio) * 0.2 + coverage * 0.2, 2)

        recs: list[str] = []
        if unreachable:
            recs.append(f"Unreachable nodes: {unreachable}. Link them or remove.")
        if dead_end_ratio > 0.1:
            recs.append("High dead-end rate — check max_retries_exceeded transitions.")

        return SimulationReport(
            total=len(results), passed=len(passed_list), failed=len(failed_list),
            dead_ends=dead_ends, broken_paths=broken, unreachable_nodes=unreachable,
            score=score, recommendations=recs,
        )
