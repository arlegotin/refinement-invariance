"""Strict CLI dispatch with distinct invocation, integrity and scientific gates."""
import argparse
import json
from pathlib import Path
import sys

from .environment import discover
from . import runner
from .artifacts import IntegrityError, WriterBusyError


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
    try:
        args=parser.parse_args(argv)
        if args.command=='discover':
            record=discover(args.output)
            summary={'schema_version':1,'output':str(args.output),'capabilities_passed':record['capabilities']['passed']}
            code=0 if record['capabilities']['passed'] else 4
        else:
            # Unsupported phases are rejected even before environment discovery.
            if args.command=='run' and args.phase!='development':
                raise ValueError('phase requires implemented selection/freeze/stress/trajectory gates')
            config=runner.load_config(args.config,expected_phase=args.phase if args.command=='run' else None)
            operation=runner.run_phase if args.command=='run' else getattr(runner,args.command.replace('-','_'))
            summary=operation(config);code=0 if summary['passed'] else 4
    except IntegrityError as error:
        print(f'rilo: integrity failure: {error}',file=sys.stderr);return 3
    except (runner.GateError,WriterBusyError) as error:
        print(f'rilo: unresolved gate: {error}',file=sys.stderr);return 4
    except (ValueError,OSError,TypeError) as error:
        print(f'rilo: {error}',file=sys.stderr);return 2
    except SystemExit as result:
        return int(result.code)
    print(json.dumps(summary,allow_nan=False));return code


if __name__=='__main__':
    raise SystemExit(main())
