"""Fresh sequential child-process RSS calibration on a declared fixture ladder."""
import json
import os
import resource
import subprocess
import sys
from time import perf_counter_ns

import numpy as np

from .circuits import Circuit, snapshot
from .configuration import method_config
from .rules import direction
from . import context


def fixture(n):
    """Deterministic nonsingular, condition-10 endpoints; no data namespace used."""
    B=np.diag(np.geomspace(1.,.1,n)); C=np.diag(np.geomspace(.1,1.,n))
    G=np.ones((n,n),dtype=np.float64)/n
    parent=Circuit([B@C],[1.]); split=Circuit([B,C],[.5,.5])
    return parent,snapshot(parent,G),split,snapshot(split,G)


def _worker(request):
    # Identical imports and input/snapshot construction for baseline and methods.
    from . import runner  # noqa: F401 -- common scientific import baseline
    n=request['dimension']; parent,ps,split,ss=fixture(n)
    before=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    method=request['method']
    if method is not None:
        local=method_config(method)
        def update():
            for circuit,snap in ((parent,ps),(split,ss)):
                if local is None: context.update_directions(circuit,snap,method['method_id'])
                else:
                    for A,G in zip(circuit.factors,snap.local_grads): direction(A,G,local)
        for _ in range(request['warmup']): update()
        update()
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    multiplier=1 if sys.platform=='darwin' else 1024
    return {'dimension':n,'pid':os.getpid(),'collector':'resource.getrusage(RUSAGE_SELF).ru_maxrss',
            'original_units':'bytes' if multiplier==1 else 'KiB','bytes_per_original_unit':multiplier,
            'original_peak_rss':peak,'original_baseline_rss':before,
            'peak_rss_bytes':int(peak*multiplier),'baseline_rss_bytes':int(before*multiplier)}


def collect_profiles(config):
    """One common baseline and one fresh child per method and dimension, sequential.

    Peak differences are not asserted to be incremental allocation measurements.
    End-to-end child wall time includes imports/setup/warmup/profiling overhead.
    """
    started=perf_counter_ns(); profiles={m['method_id']:[] for m in config['method_configs']}
    from .execution_policy import policy_for_config
    timeout=config['resources']['runtime_budget_seconds'] if policy_for_config(config).wall_clock_termination else None
    def run(n,method):
        remaining=None if timeout is None else timeout-(perf_counter_ns()-started)/1e9
        if remaining is not None and remaining<=0: raise subprocess.TimeoutExpired(['rilo.profiling representative ladder'],timeout)
        request={'dimension':n,'method':method,'warmup':config['timing']['warmup']}
        process=subprocess.run([sys.executable,'-m','rilo.profiling'],input=json.dumps(request,allow_nan=False),
                               text=True,capture_output=True,check=True,timeout=remaining)
        return json.loads(process.stdout)
    baselines=[]
    for n in config['timing']['rss_dimensions']:
        baseline=run(n,None); baselines.append(baseline)
        for method in config['method_configs']:
            record=run(n,method)
            record.update(common_baseline_pid=baseline['pid'],common_baseline_peak_rss_bytes=baseline['peak_rss_bytes'])
            profiles[method['method_id']].append(record)
    return {'schema_version':1,'policy':'representative_dimension_ladder_v1',
            'coverage':{'dimensions':config['timing']['rss_dimensions'],'condition':10.,
                        'scope':'representative fixtures; not a population-wide peak bound',
                        'inputs':'diagonal condition-10 B,C; normalized dense G; parent and depth-two split',
                        'warmup':config['timing']['warmup'],'execution':'fresh sequential subprocesses; common imports and snapshots'},
            'common_baselines':baselines,'profiles':profiles,'elapsed_ns':perf_counter_ns()-started}


if __name__=='__main__':
    print(json.dumps(_worker(json.load(sys.stdin)),allow_nan=False))
