"""Strict CLI dispatch with distinct invocation, integrity and scientific gates."""
import argparse
import json
from pathlib import Path
import sys

from .environment import discover
from . import runner
from .artifacts import IntegrityError, WriterBusyError, SuiteStore
from .analysis import freeze_protocol, analyze_suites, _validate_protocol
from .configuration import read_json


class _InvalidInvocation(ValueError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self,message):
        raise _InvalidInvocation(message)


def main(argv:list[str]|None=None)->int:
    parser=_Parser(prog='rilo',description='Refinement-invariant learning diagnostics')
    commands=parser.add_subparsers(dest='command',required=True)
    discovery=commands.add_parser('discover',help='record CPU capability and provenance')
    discovery.add_argument('--output',type=Path,required=True)
    for command in ('verify-theory','validate-harness','baseline-checks'):
        sub=commands.add_parser(command);sub.add_argument('--config',type=Path,required=True)
    run=commands.add_parser('run');run.add_argument('--phase',choices=('development','pilot','confirmatory','stress','trajectories'),required=True)
    run.add_argument('--config',type=Path,required=True)
    run.add_argument('--protocol',type=Path)
    replication=commands.add_parser('confirm-replication');replication.add_argument('--protocol',type=Path,required=True)
    freeze=commands.add_parser('freeze');freeze.add_argument('--protocol',type=Path,required=True)
    analyze=commands.add_parser('analyze');analyze.add_argument('--phase',choices=('pilot','confirmatory','trajectories'),required=True);analyze.add_argument('--protocol',type=Path,required=True)
    report=commands.add_parser('report');report.add_argument('--output',type=Path,required=True)
    report.add_argument('--artifact-root',type=Path,action='append')
    audit=commands.add_parser('audit-artifacts');audit.add_argument('--report',type=Path,required=True)
    try:
        args=parser.parse_args(argv)
        if args.command=='discover':
            record=discover(args.output)
            summary={'schema_version':1,'output':str(args.output),'capabilities_passed':record['capabilities']['passed']}
            code=0 if record['capabilities']['passed'] else 4
        elif args.command=='report':
            from .reporting import build_report
            roots=args.artifact_root
            if roots is None:
                existing=args.output/'manifest.json'
                roots=[Path(p) for p in read_json(existing)['artifact_roots']] if existing.exists() else [Path('runs/study')]
            summary=build_report(roots,args.output);code=0
        elif args.command=='audit-artifacts':
            from .reporting import audit_artifacts
            summary=audit_artifacts(args.report);code=0 if summary['passed'] else 4
        elif args.command=='freeze':
            protocol=read_json(args.protocol)
            if 'kind' in protocol:
                if protocol['kind'] not in ('trajectory_protocol_v1','trajectory_protocol_v2','trajectory_protocol_v3'):
                    raise ValueError('unknown explicit protocol kind')
                from .trajectory_protocol import freeze_trajectory_protocol
                summary=freeze_trajectory_protocol(protocol,args.protocol)
            else:summary=freeze_protocol(protocol,args.protocol)
            code=0
        elif args.command=='confirm-replication':
            protocol=read_json(args.protocol)

            if 'kind' in protocol:
                if protocol['kind'] not in ('trajectory_protocol_v1','trajectory_protocol_v2','trajectory_protocol_v3'):
                    raise ValueError('unknown explicit protocol kind')
                from .trajectory_protocol import replicate_trajectories
                summary=replicate_trajectories(protocol);code=0 if summary['passed'] else 4
            else:
                summary=runner.confirm_replication(protocol,registry=Path(protocol['config']['registry_path']));code=0 if summary['passed'] else 4
        elif args.command=='analyze':
            protocol=read_json(args.protocol)
            if 'kind' in protocol:
                if protocol['kind'] not in ('trajectory_protocol_v1','trajectory_protocol_v2','trajectory_protocol_v3'):
                    raise ValueError('unknown explicit protocol kind')
                from .trajectory_protocol import analyze_trajectories
                if args.phase!='trajectories' and args.phase!=protocol['config']['stage']:raise ValueError('analysis phase differs from trajectory stage')
                summary=analyze_trajectories(protocol)
                print(json.dumps(summary,allow_nan=False));return 0 if summary['passed'] else 4
            _validate_protocol(protocol,sealed=args.phase=='confirmatory')
            if args.phase=='pilot':
                root=Path(protocol['pilot']['artifact']).parent;provenance=protocol['pilot']['provenance']
            else:root=Path(protocol['config']['artifact_root']);provenance=protocol['provenance']
            with SuiteStore(root,provenance) as store:
                summary=analyze_suites(store,protocol,args.phase)
            code=4 if summary['claim_status'] in ('missing_or_failed_primary_rows','resource_limited','sd_precision_unresolved','mc_precision_unresolved','confirmation_admission_unresolved','independent_oracle_failed') else 0
        else:
            if args.command=='run' and args.phase=='trajectories':
                from .trajectory_protocol import run_trajectory_phase
                config=read_json(args.config)
                if config.get('kind') not in ('trajectory_config_v1','trajectory_config_v2'):raise ValueError('trajectories requires explicit trajectory configuration kind')
                summary=run_trajectory_phase(config,protocol=read_json(args.protocol) if args.protocol else None)
                print(json.dumps(summary,allow_nan=False));return 0 if summary['passed'] else 4
            # Unsupported phases are rejected even before environment discovery.
            if args.command=='run' and args.phase not in ('development','pilot','confirmatory','stress'):
                raise ValueError('phase requires implemented selection/freeze/stress/trajectory gates')
            if args.command=='run' and args.phase=='confirmatory' and args.protocol is None:raise ValueError('confirmation requires --protocol PATH')
            config=runner.load_config(args.config,expected_phase=args.phase if args.command=='run' else None)
            if args.command=='run' and args.phase=='confirmatory':summary=runner.run_confirmation(config,read_json(args.protocol))
            elif args.command=='run' and args.phase=='stress':summary=runner.run_robustness(config)
            else:
                operation=runner.run_phase if args.command=='run' else getattr(runner,args.command.replace('-','_'))
                summary=operation(config)
            code=0 if summary['passed'] else 4
    except IntegrityError as error:
        print(f'rilo: integrity failure: {error}',file=sys.stderr);return 3
    except (runner.GateError,WriterBusyError) as error:
        print(f'rilo: unresolved gate: {error}',file=sys.stderr);return 4
    except (ValueError,OSError,TypeError,KeyError) as error:
        print(f'rilo: {error}',file=sys.stderr);return 2
    except SystemExit as result:
        return int(result.code)
    print(json.dumps(summary,allow_nan=False));return code


if __name__=='__main__':
    raise SystemExit(main())
