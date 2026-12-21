"""Fit exact captions into host-selected rectangular safe areas."""
import math
import re
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

WORDS = ('人工智能 程序员 生产环境 验证码 老板 加班 下班 钱包 工资 余额 代码 模型 服务器 '
         '同事 电脑 手机 交易所 图书馆 芯片 以为 结果 终于 原来 没想到 不是 计划').split()
NUMBER = r'\d+(?:[.,:/]\d+)*(?:亿美元|万美元|亿元|万元|小时|分钟|个月|块钱|公斤|公里|美元|周|页|人|家|元|点|岁|件|张|年|月|日|天|倍|次|万|亿|%|％)?'
LATIN = r"[A-Za-z][A-Za-z0-9]*(?:[.'’_-][A-Za-z0-9]+)*"


def breaks(text, protected):
    forbidden = set()
    words = set(WORDS + list(protected))
    patterns = [NUMBER, LATIN] + [re.escape(word) for word in words if word and word in text]
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            forbidden.update(range(match.start() + 1, match.end()))
    for index in range(1, len(text)):
        if (index not in forbidden and text[index] not in '，。！？、：；）》」”】,.!?;:)]' and
                text[index-1] not in '（《「“【([' and not text[index].isspace()):
            yield index
    yield len(text)


def wrap(text, protected, font, stroke, width, height, max_lines):
    positions = list(breaks(text, protected))

    @lru_cache(None)
    def fit(start, remaining):
        if start == len(text):
            return 0, []
        if not remaining:
            return None
        best = None
        for end in positions:
            if end <= start:
                continue
            fragment = text[start:end]
            left, top, right, bottom = font.getbbox(fragment, stroke_width=stroke)
            if right - left > width:
                break
            tail = fit(end, remaining-1)
            if tail is None:
                continue
            penalty = 2 + ((width - right + left) / width)**2
            if end < len(text) and fragment[-1] not in '，！？、：；,!?;: ':
                penalty += .35
            lines = [(fragment, left, top, right-left, bottom-top)] + tail[1]
            if best is None or penalty + tail[0] < best[0]:
                best = penalty + tail[0], lines
        return best

    result = fit(0, max_lines)
    if result:
        lines = result[1]
        used = sum(line[-1] for line in lines) + (len(lines)-1) * stroke
        if used <= height and ''.join(line[0] for line in lines) == text:
            return lines, used
    return None


def overlay(size, labels, font_path, protected=()):
    canvas = Image.new('RGBA', size)
    draw = ImageDraw.Draw(canvas)
    width, height = size
    min_size = max(12, math.ceil(16 * width / 360))
    check_font = ImageFont.truetype(str(font_path), min_size)
    missing = bytes(check_font.getmask('\U0010ffff'))
    for label in labels:
        text = label['text']
        if any(not char.isspace() and bytes(check_font.getmask(char)) == missing for char in set(text)):
            raise ValueError('Missing font glyph')
        left, top, right, bottom = label['box']
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise ValueError('Invalid normalized box')
        box = round(left*width), round(top*height), round(right*width), round(bottom*height)
        available = box[2]-box[0], box[3]-box[1]
        max_lines = label.get('max_lines', 2)
        if type(max_lines) is not int or not 1 <= max_lines <= 4 or canvas.crop(box).getbbox():
            raise ValueError('Conflicting caption areas')
        largest = min(available[1], max(min_size, round(width*.095)))
        for pixels in range(largest, min_size-1, -1):
            font = ImageFont.truetype(str(font_path), pixels)
            stroke = max(1, round(pixels / 16))
            result = wrap(text, protected, font, stroke, *available, max_lines)
            if not result:
                continue
            lines, used = result
            baseline = box[1] + (available[1]-used)//2
            for fragment, offset, ascent, span, line_height in lines:
                start = box[0] + (available[0]-span)//2
                draw.text((start-offset, baseline-ascent), fragment, font=font, fill='white',
                          stroke_width=stroke, stroke_fill='black')
                baseline += line_height + stroke
            break
        else:
            raise ValueError('Caption cannot fit at readable size')
    output = BytesIO()
    canvas.save(output, format='PNG')
    output.seek(0)
    return output
