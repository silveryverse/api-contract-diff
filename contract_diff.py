"""Report a conservative subset of breaking OpenAPI 3 changes."""
import argparse
import json
import sys
from pathlib import Path

METHODS = {'get', 'put', 'post', 'delete', 'options', 'head', 'patch', 'trace'}

def operations(spec):
    for path, item in spec['paths'].items():
        for method in METHODS & item.keys():
            operation = item[method]
            parameters = {}
            for parameter in item.get('parameters', []) + operation.get('parameters', []):
                if '$ref' not in parameter:
                    key = (parameter['in'], parameter['name'])
                    parameters[key] = parameter.get('required', False)
            yield (path, method), (operation, parameters)

def changes(old, new):
    before, after = dict(operations(old)), dict(operations(new))
    findings = []
    for (path, method), (operation, params) in sorted(before.items()):
        where = f'{method.upper()} {path}'
        if (path, method) not in after:
            findings.append(f'{where}: operation removed')
            continue
        current, current_params = after[path, method]
        for (location, name), required in sorted(current_params.items()):
            if required and not params.get((location, name), False):
                findings.append(f'{where}: {location} parameter {name} is now required')
        old_body, new_body = operation.get('requestBody', {}), current.get('requestBody', {})
        if not old_body.get('required') and new_body.get('required'):
            findings.append(f'{where}: request body is now required')
        old_status = operation.get('responses', {})
        new_status = current.get('responses', {})
        for status in sorted(old_status.keys() - new_status.keys()):
            if len(status) == 3 and status.startswith('2') and status.isdigit() and '2XX' not in new_status:
                findings.append(f'{where}: success response {status} removed')
    return findings

def load(filename):
    spec = json.loads(Path(filename).read_text(encoding='utf-8'))
    if not isinstance(spec, dict) or not str(spec.get('openapi', '')).startswith('3.') or not isinstance(spec.get('paths'), dict):
        raise ValueError('expected an OpenAPI 3 JSON object with a paths mapping')
    return spec

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    parser.add_argument('candidate')
    args = parser.parse_args(argv)
    try:
        findings = changes(load(args.baseline), load(args.candidate))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f'contract-diff: {exc}', file=sys.stderr)
        return 2
    print('\n'.join(findings) if findings else 'No checked breaking changes found.')
    return int(bool(findings))

if __name__ == '__main__':
    sys.exit(main())
