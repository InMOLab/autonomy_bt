"""Run one runner unchanged, with the measurements of _measure_hooks.py installed (see its docstring for the spec keys).

    python _run_measured.py <runner.py> <spec JSON>        (working directory: the autonomy_bt repository root)

The runner (_run_single.py or _run_static.py) executes as if started directly. The hooks are installed when it imports
the scenario's simulator, after all its config overrides. Prints the runner's output, including its RESULT_JSON line,
followed by a RESULT_EXTRA line.
"""
import contextlib
import importlib
import io
import json
import os
import runpy
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _measure_hooks as H  # noqa: E402

runner, spec_json = sys.argv[1], sys.argv[2]
spec = json.loads(spec_json)
_import_module = importlib.import_module


def import_module(name, package=None):
    module = _import_module(name, package)
    if name.endswith('.sim.sim') and not H.INSTALLED:
        H.install(spec, static=os.path.basename(runner).startswith('_run_static'))
    return module


importlib.import_module = import_module
sys.argv = [runner, spec_json]
captured = io.StringIO()
with contextlib.redirect_stdout(captured):
    runpy.run_path(runner, run_name='__main__')
text = captured.getvalue()
print(text, end='')
result = next((json.loads(line[len('RESULT_JSON:'):]) for line in text.splitlines() if line.startswith('RESULT_JSON:')), {})
print('RESULT_EXTRA:' + json.dumps(H.finish(result)))
