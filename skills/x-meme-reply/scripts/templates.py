"""Local-only relevance, original identity and repeat control for meme templates."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sqlite3
import time
import unicodedata
from urllib.parse import urlsplit

from PIL import Image, ImageOps

DAY = 86400
SCENES = {
    'pressure': '老板 上班 加班 打工 开会 工位 甲方 催促 截止 boss deadline work_burnout',
    'crowd': '围观 抢购 拥挤 排队 一群 群聊 人群 crowd queue group_pressure',
    'wallet': '余额 钱包 结账 消费 省钱 付费 买单 还款 购物 掏钱 wallet money payment bargaining',
    'conflict': '争执 争吵 争论 对峙 辩论 质问 互怼 吵架 fight argue anger',
    'panic': '亏损 暴跌 恐慌 崩溃 惊恐 救命 着火 手忙脚乱 panic crisis denial_crisis',
    'regret': '后悔 错过 早知道 失落 遗憾 痛哭 懊悔 regret crying sad_disappointment',
    'contrast': '以为 没想到 选择 反而 前后 对比 反转 反差 contrast choice expectation_reality',
    'exhaustion': '疲惫 下班 累了 躺平 耗尽 瘫倒 没电 疲劳 tired exhausted',
}
SERIES = (
    '海绵宝宝 海綿寶寶 派大星 章鱼哥 spongebob patrickstar squidward',
    '辛普森 荷马 荷馬 simpsons homersimpson', '柴犬 柴狗 doge cheems shibainu',
    '蝙蝠侠 蝙蝠俠 batman', '猫和老鼠 貓和老鼠 汤姆猫 傑利鼠 tomandjerry tomjerry',
    '皮卡丘 宝可梦 寶可夢 pikachu pokemon', '豆豆先生 憨豆 mrbean', '哈利波特 harrypotter',
    '蜘蛛侠 蜘蛛俠 spiderman', '德雷克 drake', '哆啦a梦 哆啦a夢 doraemon',
    '瑞克和莫蒂 rickandmorty', '超能先生 超人总动员 mrincredible theincredibles',
    '鱿鱼游戏 魷魚遊戲 squidgame', '灌篮高手 灌籃高手 slamdunk', '蘑菇头 蘑菇頭',
    '佩佩蛙 悲伤蛙 悲傷蛙 pepethefrog', 'wojak doomer soyjak', '美國隊長 美国队长 captainamerica',
    '鹦鹉兄弟 鸚鵡兄弟', '周杰伦 周杰倫 jaychou', 'picard 派卡德 patrickstewart',
    'doctormanhattan drmanhattan 曼哈顿博士 曼哈頓博士',
)


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def fold(text):
    return unicodedata.normalize('NFKC', text).casefold()


def tokens(text):
    text = fold(text)
    words = set(re.findall(r'[a-z0-9]+(?:[_-][a-z0-9]+)*', text))
    for phrase in re.findall(r'[\u3400-\u9fff]+', text):
        words.update(phrase[pos:pos+2] for pos in range(len(phrase)-1))
    return words


def scenes(text):
    lowered = fold(text)
    return {key for key, aliases in SCENES.items() if any(word in lowered for word in aliases.split())}


def fields(row, *names):
    return ' '.join(str(row.get(name) or '') for name in names)


def series(row):
    labels = re.sub(r'[\W_]', '', fold(fields(row, 'name', 'name_zh', 'tags', 'content_summary_zh')))
    found = {aliases.split()[0] for aliases in SERIES if any(word in labels for word in aliases.split())}
    name = re.sub(r'[\W_]', '', fold(row.get('name', '')))
    if not found and name and not re.fullmatch(r'(?:模板|template|meme|image|blank)?\d*', name):
        found.add(re.sub(r'(?:簡易版|简易版|留白版|空白版|blank|v?\d+)$', '', name) or name)
    found.update(str(row[key]) for key in ('family_id', 'series_id', 'character_id') if row.get(key))
    return {digest('series:' + value) for value in found}


def direct_ids(row):
    keys = ('id', 'canonical_template_id', 'variant_of', 'duplicate_of_id', 'sha256',
            'decoded_pixel_sha256', 'normalized_pixel_sha256', 'source_media_sha256',
            'normalized_sequence_sha256')
    values = {str(row[key]) for key in keys if row.get(key)} | set(row.get('aliases') or [])
    for key in ('image_url', 'source_url'):
        url = urlsplit(row.get(key) or '')
        if url.hostname and url.path.strip('/'):
            values.add(url.hostname.lower() + url.path.rstrip('/'))
    return {digest('source:' + value) for value in values}


def identities(row):
    return direct_ids(row) | set(row.get('_original_ids', ()))


def bind_originals(rows):
    """Resolve transitive aliases before filtering, including ineligible bridge rows."""
    parents = {}

    def root(key):
        parents.setdefault(key, key)
        while parents[key] != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    for row in rows:
        signature = row['sha256']
        if not isinstance(signature, str) or not re.fullmatch('[0-9a-f]{64}', signature):
            raise ValueError('Invalid template digest')
        anchor = root(digest('source:' + signature))
        for key in direct_ids(row):
            parents[root(key)] = anchor
    members, preferred = {}, {}
    for key in parents:
        members.setdefault(root(key), set()).add(key)
    for row in rows:
        group = root(digest('source:' + row['sha256']))
        identifier = row.get('canonical_template_id') or row.get('variant_of') or row.get('duplicate_of_id')
        choice = (0, str(identifier)) if identifier else (1, row['sha256'])
        preferred[group] = min(choice, preferred.get(group, choice))
    for row in rows:
        group = root(digest('source:' + row['sha256']))
        row['_original'] = preferred[group][1]
        row['_original_ids'] = sorted(members[group])
    return rows


def visual_hashes(image):
    """Directional luminance signatures; compare full, mirrored and centered crops."""
    gray = image.convert('L')
    result = []
    for margin in (0, .05, .10):
        left, top = round(gray.width * margin), round(gray.height * margin)
        crop = gray.crop((left, top, gray.width-left, gray.height-top))
        for view in (crop, ImageOps.mirror(crop)):
            pixels = list(view.resize((17, 16), Image.Resampling.LANCZOS).getdata())
            bits = [value > pixels[index+1] for index, value in enumerate(pixels) if index % 17 != 16]
            signature = sum(bit << index for index, bit in enumerate(bits))
            if 20 <= sum(bits) <= 236:
                result.append(f'{signature:064x}')
    return result


def near_duplicate(signatures, previous):
    return any(bin(int(current, 16) ^ other).count('1') <= 5
               for current in signatures for other in previous)


def media_path(root, row):
    relative = Path(row['path'])
    path = (root / relative).resolve(strict=True)
    if relative.is_absolute() or '..' in relative.parts or not path.is_relative_to(root.resolve()):
        raise ValueError('Unsafe template path')
    if not path.is_file() or path.stat().st_size > 15 * 1024 * 1024:
        raise ValueError('Invalid template size')
    if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
        raise ValueError('Template changed')
    return path


def load_library(manifest, kind):
    data = json.loads(Path(manifest).read_bytes())
    if data['media_kind'] != kind or len(data['templates']) != data['count']:
        raise ValueError('Unexpected library kind or size')
    return bind_originals(data['templates'])


def features(row):
    visual = fields(row, 'name', 'name_zh', 'content_summary_zh', 'roles_emotions', 'relationship')
    suitable = fields(row, 'suitable_scenarios', 'meaning', 'reversal_mechanism')
    avoided = fields(row, 'unsuitable_scenarios')
    return scenes(visual), scenes(suitable + ' ' + fields(row, 'tags')), scenes(avoided)


def relevance(row, query_tokens, wanted, language, scene_sets):
    def hits(*names):
        return len(query_tokens & tokens(fields(row, *names)))
    visual, suitable, avoided = scene_sets
    positive = (3 * hits('suitable_scenarios') + 2.5 * hits('tags') + 1.5 * hits('name', 'name_zh')
                + 2.5 * hits('meaning', 'relationship', 'content_summary_zh', 'reversal_mechanism')
                + 5 * len(wanted & visual) + 2 * len(wanted & suitable))
    if not positive:
        return 0
    bonus = (1.5 if language == 'zh-CN' else 2) if row.get('language_preference') == language else 0
    return positive + bonus - 2.5 * hits('unsuitable_scenarios') - 6 * len(wanted & avoided)


class History:
    def __init__(self, events=(), now=None, library=()):
        self.uses = Counter()
        self.blocked, self.families, self.lost, self.visual = set(), set(), set(), set()
        now = time.time() if now is None else now
        groups = {key: row['_original_ids'] for row in library for key in row['_original_ids']}
        distance = 0
        for event in sorted(events, key=lambda entry: entry['at'], reverse=True):
            keys = set(event['ids'])
            for key in event['ids']:
                keys.update(groups.get(key, ()))
            age = now - event['at']
            if event['lost']:
                if age < 2 * DAY:
                    self.lost.update(keys)
                continue
            distance += 1
            self.uses.update(keys)
            if distance <= 300 or age < 7 * DAY:
                self.blocked.update(keys)
                self.visual.update(int(value, 16) for value in event['visual'])
            if age < DAY:
                self.families.update(event['series'])

    def excludes(self, row, signatures=()):
        return bool(self.blocked & identities(row) or self.families & series(row)
                    or near_duplicate(signatures, self.visual))


def history(path, request_id=None, delivered=(), lost=(), *, library=()):
    """Snapshot or atomically acknowledge a delivery. Only timestamps and hashes persist."""
    path = Path(path)
    if not delivered and not path.exists():
        return History()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError('History must be local')
    database = sqlite3.connect(path)
    try:
        with database:
            database.execute('CREATE TABLE IF NOT EXISTS deliveries (request TEXT PRIMARY KEY, at REAL, data TEXT)')
            if delivered:
                database.execute('BEGIN IMMEDIATE')
            rows = database.execute('SELECT request, at, data FROM deliveries ORDER BY at DESC').fetchall()
            events = (dict(event, at=stamp) for _, stamp, data in rows for event in json.loads(data))
            snapshot = History(events, library=library)
            if delivered:
                if not request_id or len(delivered) > 2:
                    raise ValueError('Invalid delivery')
                key = digest(request_id)
                if len(delivered) + len(lost) == 2:
                    first, second = [*delivered, *lost]
                    if identities(first) & identities(second):
                        raise ValueError('Duplicate original in delivery')
                records = [dict(ids=sorted(direct_ids(row)), series=sorted(series(row)),
                                visual=row.get('_visual', []), lost=False) for row in delivered]
                records.extend(dict(ids=sorted(direct_ids(row)), lost=True) for row in lost)
                encoded = json.dumps(records, sort_keys=True)
                for previous, _, data in rows:
                    if previous == key:
                        if data != encoded:
                            raise ValueError('Conflicting delivery')
                        return snapshot
                if any(snapshot.excludes(row, row.get('_visual', [])) for row in delivered):
                    raise ValueError('Template used since selection')
                database.execute('INSERT INTO deliveries VALUES (?,?,?)', (key, time.time(), encoded))
            return snapshot
    finally:
        database.close()


def draw(pool, seed):
    generator = random.Random(seed)
    order = ('new', 'new', 'explore', 'new', 'rare', 'new', 'new', 'rare', 'explore')[:len(pool)]
    picked = {}

    def take(position, options, explore=False):
        choices = sorted(options, key=lambda entry: entry['cost'])
        if not explore:
            choices = choices[:15]
        weights = [1 / (1 + entry['cost'] / (30 if explore else 6)) for entry in choices]
        selected = choices[0] if position == 0 else generator.choices(choices, weights=weights)[0]
        picked[position] = selected
        pool.remove(selected)

    for position, tier in enumerate(order):
        for count in {'new': (0,), 'rare': (1, 2), 'explore': ()}[tier]:
            choices = [entry for entry in pool if entry['uses'] == count and not entry['lost']]
            if choices:
                take(position, choices)
                break
    for position, tier in enumerate(order):
        if position not in picked:
            choices = [entry for entry in pool if not entry['lost']] or pool
            if tier != 'explore':
                choices = [entry for entry in choices if not entry['uses']] or choices
            take(position, choices, tier == 'explore')
    return [picked[index] for index in range(len(order))] + sorted(pool, key=lambda entry: (entry['lost'], entry['cost']))


def shortlist(manifest, kind, query, language, request_id, lane=None, recent=None, excluded=(), *, library=None):
    """Return up to nine usable originals, never sample an unrelated template."""
    if not request_id or lane not in (None, 'A', 'B') or language not in ('zh-CN', 'en'):
        raise ValueError('Invalid selection inputs')
    manifest = Path(manifest).resolve()
    recent = recent or History()
    query_tokens, wanted = tokens(query), scenes(query)
    seen = set().union(*(identities(row) for row in excluded))
    visual = {int(value, 16) for row in excluded for value in row.get('_visual', [])}
    index_path = Path(__file__).resolve().parents[1] / 'assets' / 'features.json'
    index = json.loads(index_path.read_bytes()) if index_path.exists() else {}
    ranked = []
    for row in library if library is not None else load_library(manifest, kind):
        if row['technical_eligible'] is not True or row['language_preference'] not in ('any', language):
            continue
        if lane and int(digest(request_id + ':' + row['_original'])[:2], 16) % 2 != 'AB'.index(lane):
            continue
        cached = index.get(row['sha256'])
        scene_sets = [set(values) for values in cached['scenes']] if cached else features(row)
        score = relevance(row, query_tokens, wanted, language, scene_sets)
        if score <= 0 or recent.excludes(row) or seen & identities(row):
            continue
        ranked.append((score, scene_sets[0] | scene_sets[1], row))
    ranked.sort(key=lambda entry: -entry[0])
    counts, pool = Counter(), []
    while ranked and len(pool) < 60:
        def adjusted(entry):
            return entry[0] - 4 * sum(counts[key] for key in entry[1]) / max(1, len(entry[1]))
        selected = max(ranked[:36], key=adjusted)
        ranked.remove(selected)
        _, categories, row = selected
        keys = identities(row)
        if keys & seen:
            continue
        seen.update(keys)
        counts.update(categories)
        uses = max(recent.uses[key] for key in keys)
        lost = bool(keys & recent.lost)
        cost = len(pool) + 4 * math.log2(1 + uses) + 12 * lost
        pool.append(dict(row=row, uses=uses, lost=lost, cost=cost))
    result = []
    for entry in draw(pool, request_id + ':' + (lane or 'single')):
        row = entry['row']
        try:
            path = media_path(manifest.parent, row)
            with Image.open(path) as image:
                if (image.format == 'GIF') != (kind == 'gif') or image.size != (row['width'], row['height']):
                    continue
                image.load()
                signatures = visual_hashes(image) if kind == 'static' else []
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
        if near_duplicate(signatures, visual | recent.visual):
            continue
        visual.update(int(value, 16) for value in signatures)
        result.append(dict(row, _visual=signatures))
        if len(result) == 9:
            break
    return result
