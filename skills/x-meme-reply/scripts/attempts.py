"""Private, request-scoped retry accounting for the offline host handoff."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3

from meme_runtime import CreationError, failure
from templates import digest


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False))


@contextmanager
def workspace(history_path, request_id):
    path = Path(history_path)
    base = path.parent / ('.' + path.name + '.work')
    folder = base / digest(request_id)
    if base.is_symlink() or folder.is_symlink():
        raise CreationError('unsafe_workspace')
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder.mkdir(mode=0o700, exist_ok=True)
    database = folder / 'state.sqlite'
    if database.is_symlink():
        raise CreationError('unsafe_workspace')
    connection = sqlite3.connect(database)
    try:
        with connection:
            connection.execute('CREATE TABLE IF NOT EXISTS progress (id INTEGER PRIMARY KEY, data TEXT)')
            connection.execute('BEGIN IMMEDIATE')
            record = connection.execute('SELECT data FROM progress WHERE id=1').fetchone()
            state = json.loads(record[0]) if record else {'lanes': {}}
            yield state, folder
            connection.execute('INSERT OR REPLACE INTO progress VALUES (1,?)', (json.dumps(state),))
    finally:
        connection.close()


def bind(state, cfg, manifest, source, action):
    settings = [cfg[key] for key in ('language', 'media_mode', 'gif_ratio', 'variant_count', 'scoring')]
    signature = fingerprint([settings, hashlib.sha256(manifest.read_bytes()).hexdigest()])
    if state.setdefault('settings', signature) != signature:
        raise CreationError('request_changed')
    if action != 'candidates' and state.setdefault('source', digest(source)) != digest(source):
        raise CreationError('source_changed')
    if state.get('stopped'):
        raise CreationError('replacement_exhausted')
    if action == 'render' and cfg['scoring'] and not state.get('pair'):
        raise CreationError('preview_required')


def pool_for(lane, query, rows, recent, lookup):
    key = digest(query)
    if lane.get('query') != key and not lane.get('image') and not (lane.get('avoid') and lane.get('query')):
        if lane.get('correction'):
            raise CreationError('keep_template')
        if lane.get('lookups', 0) >= 2:
            raise CreationError('lookup_budget')
        lane['lookups'] = lane.get('lookups', 0) + 1
        lane['query'] = key
        lane['pool'] = [[row['sha256'], row['_visual']] for row in lookup()]
    return [dict(rows[signature], _visual=visual) for signature, visual in lane['pool']
            if not recent.excludes(rows[signature], visual)]


def correction_key(plan, index):
    labels = [dict(label, text=None) if position == index else label
              for position, label in enumerate(plan['labels'])]
    return fingerprint([plan['selected'], plan['compared'], plan['fixed'], labels])


def start(lane, plan):
    signature = fingerprint(plan)
    if lane.get('plan') == signature:
        return
    if lane.get('image'):
        raise CreationError('retained_plan_changed')
    if lane.get('attempts', 0) >= 2:
        raise CreationError('content_budget')
    if lane.get('correction') and lane['correction'] != correction_key(plan, lane['index']):
        raise CreationError('rewrite_label_only')
    lane['attempts'] = lane.get('attempts', 0) + 1
    lane['plan'] = signature


def incomplete(state, cause):
    result = dict(status='incomplete', failure=cause)
    if state.get('first'):
        result['first_cause'] = state['first']
    elif cause['stage'] == 'production' and cause.get('lane'):
        state['first'] = cause
    return result


def reject_pair(state, pools, verdict):
    """Called only after validation of an explicit negative, image-bound verdict."""
    cause = failure(CreationError('duplicate_original'), 'comparison')
    if state.get('rejected'):
        state['stopped'] = True
        return incomplete(state, cause)
    state['rejected'] = dict(pair=state.pop('pair'), verdict=fingerprint(verdict))
    state['first'] = cause
    options = []
    for label, lane in state['lanes'].items():
        if lane['attempts'] != 1:
            continue
        available = [row for row in pools[label] if row['sha256'] != lane['selected']]
        if len(available) >= 3 or lane['lookups'] < 2:
            options.append((len(available) >= 3, len(available), 2-lane['lookups'], label))
    if not options:
        state['stopped'] = True
        return incomplete(state, failure(CreationError('no_replacement_budget'), 'comparison'))
    enough, count, _, label = max(options)
    lane = state['lanes'][label]
    lane['avoid'] = lane.pop('selected')
    lane['avoid_visual'] = dict(lane['pool'])[lane['avoid']]
    lane['previous_image'] = lane.pop('image')
    lane['pool'] = [item for item in lane['pool'] if item[0] != lane['avoid']]
    if not enough:
        lane.pop('query')
    state['replacement'] = label
    cause.update(lane=label, correction='replace_original_once')
    return dict(status='incomplete', failure=cause, repair=dict(lane=label, remaining=count, lookup=not enough))
