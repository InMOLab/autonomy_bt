"""Measurements added to an unchanged runner (_run_single.py or _run_static.py) by _run_measured.py.

Used by Table 5 (run_table5_agreement.py) and the team-size test of Section 5.4 (run_sec54_scaling.py).
`install(spec, static)` is called when the runner imports the scenario's simulator, i.e. after the runner has applied
every config override and before the simulator and the behaviour trees are built. Spec keys (all optional):

    wrapper_rounds   CentralisationWrapper protocol rounds among the proxies per leader tick, K >= 1 (1 = the design
                     of plugins/cen_wrapper/bt_nodes.py). The messages relayed from outside the cluster are the same in
                     every round of a tick, and the leader still broadcasts once per tick.
    cost             1: execution time (perf_counter; each run is a single-threaded process) of every robot's BT tick
                     and of every AssignTask decision, by robot role and by whether a follower is within the leader's
                     range at the start of the tick.
    payload          1: outbox sizes in bytes of the compact JSON encoding of `encoded_size`, sampled at the ticks where
                     the runner counts fields (dynamic: every 10th tick; static: every tick).
    tick_log         1 (static runs, with cost): per tick up to the final allocation, the leader's allocation time (all
                     proxy rounds of the tick), the largest and the summed allocation time of a follower, and the proxy
                     rounds run; written as one compact JSON metric `tick_log` (ms).

`finish(result)` turns what was collected into scalar metrics (using the runner's own result, e.g. its tick count or
last allocation change); _run_measured.py prints them as RESULT_EXTRA.
"""
import json
import numbers
import time

INSTALLED = False
STATIC = False
SPEC = {}
TICK = 0              # BT ticks completed (incremented when a tick starts)
_executor = []        # robot whose tree is running (stack)
_cost = {}
_payload = {'leader': 0, 'followers': 0, 'samples': 0}
_cum = {}             # static runs: cumulative values per tick, index t = ticks 1..t
_rounds = []          # wrapper rounds of every leader tick


# ── message size ──────────────────────────────────────────────────────────────

def _plain(obj):
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_plain(v) for v in obj]
    if hasattr(obj, 'task_id') or hasattr(obj, 'agent_id'):
        ident = obj.task_id if hasattr(obj, 'task_id') else obj.agent_id
        pos = getattr(obj, 'position', None)
        return [_plain(ident)] + ([] if pos is None else [round(float(pos[0]), 3), round(float(pos[1]), 3)])
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, numbers.Integral):
        return int(obj)
    if isinstance(obj, numbers.Real):
        return round(float(obj), 3)
    if hasattr(obj, 'x') and hasattr(obj, 'y'):   # pygame Vector2
        return [round(float(obj.x), 3), round(float(obj.y), 3)]
    return str(obj)


def encoded_size(obj):
    """Bytes of `obj` as compact UTF-8 JSON (no spaces): robot and task objects as [id, x, y], vectors as [x, y],
    reals rounded to 3 decimals, dictionary keys as strings. The runners' field count treats objects the same way."""
    return len(json.dumps(_plain(obj), separators=(',', ':'), ensure_ascii=False).encode('utf-8'))


# ── installation ──────────────────────────────────────────────────────────────

def install(spec, static):
    global INSTALLED, STATIC, SPEC
    INSTALLED, STATIC, SPEC = True, static, spec
    import plugins.cen_wrapper.bt_nodes as N
    from core import bt_nodes_common as BC
    from platforms.pygame.base_agent import BaseAgent
    from platforms.pygame.bt_runner import BTRunner

    if spec.get('wrapper_rounds') is not None:
        assert int(spec['wrapper_rounds']) >= 1, 'wrapper_rounds must be at least 1'
        N.CentralisationWrapper.run = _wrapper_run(N, int(spec['wrapper_rounds']))
    if spec.get('cost'):
        _install_cost(BaseAgent, BC)
    _install_step(BTRunner)


def _install_step(BTRunner):
    original = BTRunner.step

    async def step(self):
        global TICK
        TICK += 1
        _tick_rounds[0] = 0
        _leader[0] = next((a for a in self.agents if a.type == 'Leader'), None)
        await original(self)
        if SPEC.get('payload') and (STATIC or TICK % 10 == 0):
            leader = sum(encoded_size(a.message_to_share) for a in self.agents if a.type == 'Leader')
            followers = sum(encoded_size(a.message_to_share) for a in self.agents if a.type != 'Leader')
            _payload['leader'] += leader
            _payload['followers'] += followers
            _payload['samples'] += 1
            if STATIC:
                _append('payload_bytes', leader + followers)
        if STATIC:
            tick_alloc_leader = _cost.pop('_tick_alloc_leader_ns', 0)
            tick_alloc_followers = _cost.pop('_tick_alloc_followers_ns', 0)
            _append('cpu_leader_ns', _cost.pop('_tick_leader_ns', 0))
            _append('cpu_followers_ns', _cost.pop('_tick_followers_ns', 0))
            _append('alloc_leader_ns', tick_alloc_leader)
            _append('alloc_followers_ns', tick_alloc_followers)
            _append('wrapper_rounds', _tick_rounds[0])
            if SPEC.get('tick_log'):
                _tick_log['L'].append(tick_alloc_leader)
                _tick_log['Fmax'].append(max(_tick_follower_alloc.values(), default=0))
                _tick_log['Fsum'].append(tick_alloc_followers)
                _tick_log['R'].append(_tick_rounds[0])
                _tick_follower_alloc.clear()

    BTRunner.step = step


_tick_rounds = [0]   # wrapper rounds run in the current tick
_leader = [None]     # the leader robot (set at the start of every tick)
_tick_follower_alloc = {}                          # tick_log: follower id -> allocation ns in the current tick
_tick_log = {'L': [], 'Fmax': [], 'Fsum': [], 'R': []}   # tick_log: per tick (static runs)


def _append(name, value):
    series = _cum.setdefault(name, [0])
    series.append(series[-1] + value)


def _add(key, value):
    _cost[key] = _cost.get(key, 0) + value


# ── cost ──────────────────────────────────────────────────────────────────────

def _leader_radius():
    from core.utils import config
    return float(config['agents']['types']['Leader']['communication_radius'])


def _install_cost(BaseAgent, BC):
    run_tree = BaseAgent.run_tree

    async def timed_run_tree(self):
        _executor.append(self)
        t0 = time.perf_counter_ns()
        try:
            return await run_tree(self)
        finally:
            dt = time.perf_counter_ns() - t0
            _executor.pop()
            if self.type == 'Leader':
                _add('leader_ns', dt)
                _add('_tick_leader_ns', dt)
            else:
                # within the leader's range at the start of the tick (whatever the design does with it)
                leader = _leader[0]
                inrange = leader is not None and self.position.distance_to(leader.position) <= _leader_radius()
                _add('inrange_ns' if inrange else 'outrange_ns', dt)
                _add('inrange_n' if inrange else 'outrange_n', 1)
                _add('_tick_followers_ns', dt)

    BaseAgent.run_tree = timed_run_tree
    decide = BC.AssignTask._decide

    def timed_decide(self, agent, blackboard):
        t0 = time.perf_counter_ns()
        try:
            return decide(self, agent, blackboard)
        finally:
            dt = time.perf_counter_ns() - t0
            leader = bool(_executor) and _executor[-1].type == 'Leader'
            _add('alloc_leader_ns' if leader else 'alloc_followers_ns', dt)
            _add('alloc_leader_calls' if leader else 'alloc_followers_calls', 1)
            _add('_tick_alloc_leader_ns' if leader else '_tick_alloc_followers_ns', dt)
            if SPEC.get('tick_log') and not leader and _executor:
                fid = _executor[-1].agent_id
                _tick_follower_alloc[fid] = _tick_follower_alloc.get(fid, 0) + dt

    BC.AssignTask._decide = timed_decide


# ── CentralisationWrapper with several protocol rounds per tick ───────────────

def _wrapper_run(N, rounds):
    """CentralisationWrapper.run of plugins/cen_wrapper/bt_nodes.py with its proxy update repeated `rounds` times
    within the tick. With rounds == 1 it is the original method statement for statement."""
    import pygame

    async def run(self, agent, blackboard):
        agents = blackboard['local_agents_info']

        local_follower_ids = {a.agent_id for a in agents if a.type != 'Leader'}
        entering_ids = local_follower_ids - set(self.proxies)
        self.proxy_outboxes = {fid: o for fid, o in self.proxy_outboxes.items() if fid in local_follower_ids}
        self.proxy_last_messages = {fid: o for fid, o in self.proxy_last_messages.items() if fid in local_follower_ids}
        self.proxies = {fid: p for fid, p in self.proxies.items() if fid in local_follower_ids}
        local_task_ids = set(blackboard.get('local_tasks_info', {}).keys())

        outside_messages, boundary_ids = self._collect_outside_messages(agent.messages_received, local_follower_ids)
        for message in agent.messages_received:
            if message.get('agent_id') in entering_ids and message.get('type') != 'Leader':
                outside_messages.append(N._strip_nested_relay(message))
        if not self.inbound:
            outside_messages = []

        export_ids = boundary_ids if self.outbound else set()
        used = 0
        while used < rounds:
            outbox_snapshot = {
                fid: self._sanitize_cached_outbox(msg, local_follower_ids, local_task_ids)
                for fid, msg in self.proxy_outboxes.items()
            }
            current_tick_allocations = {}
            current_tick_primary = {}
            proxy_messages = {}
            for target_agent in agents:
                if target_agent.type == 'Leader':
                    continue
                follower_id = target_agent.agent_id
                if follower_id not in self.proxies:
                    self.proxies[follower_id] = N.FollowerProxy(follower_id, target_agent.position)
                proxy = self.proxies[follower_id]
                proxy.position = pygame.Vector2(target_agent.position)
                proxy.messages_received = [
                    msg for other_follower_id, msg in outbox_snapshot.items()
                    if other_follower_id != follower_id and msg
                ] + list(outside_messages)
                proxy.message_to_share = {}
                target_blackboard = dict(blackboard)
                await self.children[0].run(proxy, target_blackboard)
                primary = target_blackboard.get('assigned_task_id')
                current_tick_primary[follower_id] = primary

                bundle = proxy.message_to_share.get('planned_tasks_id') if proxy.message_to_share else None
                if not bundle:
                    bundle = [primary] if primary is not None else []
                current_tick_allocations[follower_id] = list(bundle)

                self.proxy_outboxes[follower_id] = dict(proxy.message_to_share) if proxy.message_to_share else {}
                if proxy.message_to_share:
                    self.proxy_last_messages[follower_id] = dict(proxy.message_to_share)
                    if follower_id in export_ids:
                        proxy_messages[follower_id] = dict(proxy.message_to_share)

                if hasattr(target_agent, 'set_planned_tasks'):
                    target_agent.set_planned_tasks(list(proxy.planned_tasks))
            used += 1
        _rounds.append(used)
        _tick_rounds[0] += used

        agent.reset_messages_received()

        plan = {
            'task_allocations': dict(current_tick_allocations),
            'proxy_messages': proxy_messages,
            'created_at': time.time(),
        }
        if self.outbound and self.export == "merged":
            plan['proxy_common'], plan['proxy_own'] = self._merged_export()
        blackboard['central_plan'] = plan

        if self._is_consensus_reached(current_tick_primary):
            return N.Status.SUCCESS
        self.previous_allocations = current_tick_primary.copy()
        return N.Status.RUNNING

    return run


# ── summary ───────────────────────────────────────────────────────────────────

def finish(result):
    """Scalar metrics from what was collected; `result` is the runner's own RESULT_JSON payload."""
    out = {}
    ticks = result.get('ticks') or 0
    if STATIC:
        last = int(result.get('last_change_tick') or 0)
        for name, series in _cum.items():
            unit = 1e6 if name.endswith('_ns') else 1
            key = name[:-3] + '_ms' if name.endswith('_ns') else name
            out[f'{key}_to_convergence'] = series[min(last, len(series) - 1)] / unit
            out[f'{key}_total'] = series[-1] / unit
    if STATIC and SPEC.get('tick_log'):
        last = int(result.get('last_change_tick') or 0)
        out['tick_log'] = json.dumps({k: [round(v / 1e6, 3) if k != 'R' else v for v in series[:last]]
                                      for k, series in _tick_log.items()}, separators=(',', ':'))
    if SPEC.get('payload') and _payload['samples']:
        out['payload_leader_bytes_per_tick'] = _payload['leader'] / _payload['samples']
        out['payload_follower_bytes_per_tick'] = _payload['followers'] / _payload['samples']
        out['payload_total_bytes_est'] = (out['payload_leader_bytes_per_tick'] + out['payload_follower_bytes_per_tick']) * ticks
    if SPEC.get('cost') and ticks:
        out['cpu_leader_ms_per_tick'] = _cost.get('leader_ns', 0) / 1e6 / ticks
        out['cpu_followers_ms_per_tick'] = (_cost.get('inrange_ns', 0) + _cost.get('outrange_ns', 0)) / 1e6 / ticks
        for side in ('inrange', 'outrange'):
            n = _cost.get(f'{side}_n', 0)
            out[f'cpu_follower_{side}_ms_per_follower_tick'] = _cost.get(f'{side}_ns', 0) / 1e6 / n if n else None
        out['followers_inrange_mean'] = _cost.get('inrange_n', 0) / ticks
        out['alloc_leader_ms_per_tick'] = _cost.get('alloc_leader_ns', 0) / 1e6 / ticks
        out['alloc_followers_ms_per_tick'] = _cost.get('alloc_followers_ns', 0) / 1e6 / ticks
        out['alloc_leader_calls_per_tick'] = _cost.get('alloc_leader_calls', 0) / ticks
        out['alloc_followers_calls_per_tick'] = _cost.get('alloc_followers_calls', 0) / ticks
    if _rounds:
        out['wrapper_rounds_mean'] = sum(_rounds) / len(_rounds)
        out['wrapper_rounds_max'] = max(_rounds)
    return out
