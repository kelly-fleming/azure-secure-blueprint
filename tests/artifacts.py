"""One fail-closed entry point for fresh, locally compiled ARM artifacts."""

from pathlib import Path

from arm_inspector import InspectionError, load_template, require_property, walk_resource_entries


ROOT = Path(__file__).resolve().parents[1]


def load_fresh_artifact(path, sources):
    """Reject missing/stale inputs without compiling or evaluating expressions."""
    template = load_template(path)
    try:
        artifact_time = Path(path).stat().st_mtime_ns
        for source in sources:
            if Path(source).stat().st_mtime_ns > artifact_time:
                raise InspectionError(f'{path}: stale relative to {source}; regenerate fresh Bicep output')
    except OSError as error:
        raise InspectionError(f'{path}: cannot establish artifact freshness: {error}') from error
    return template


def load_artifact(name='main.json'):
    sources = [ROOT / 'bicepconfig.json', *(ROOT / 'infra').rglob('*.bicep')]
    if name == 'dev.parameters.json':
        sources.append(ROOT / 'params/dev.bicepparam')
    elif name != 'main.json':
        raise InspectionError(f'Unsupported compiled artifact: {name}')
    return load_fresh_artifact(ROOT / 'build' / name, sources)


def module_template(template, name):
    matches = [resource for owner, resource in walk_resource_entries(template)
               if owner is template and resource['type'] == 'Microsoft.Resources/deployments'
               and resource.get('name') == name]
    if len(matches) != 1:
        raise InspectionError(f'{name}: expected one inline module deployment')
    nested = require_property(matches[0], 'properties', 'template', literal=False)
    if not isinstance(nested, dict):
        raise InspectionError(f'{name}: inline module template must be an object')
    return nested
