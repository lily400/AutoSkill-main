import re
from typing import Any, Dict, List, Optional


def _norm(s: str) -> str:
    return s.replace('\r\n', '\n').replace('\r', '\n')


def _extract_rewrite_mode(payload: Dict[str, Any]) -> bool:
    return str(payload.get('mode', '')).lower() == 'rewrite'


def _user_has_nonvegan_recipe(user_message: str) -> bool:
    msg = user_message.lower()
    vegan_markers = ['vegan', '纯素', '素食', 'plant-based']
    nonvegan_markers = [
        'egg', 'eggs', 'milk', 'butter', 'cream', 'cheese', 'yogurt', 'paneer',
        'chicken', 'beef', 'pork', 'fish', 'shrimp', 'honey', 'ghee',
        '蛋', '牛奶', '黄油', '奶油', '奶酪', '酸奶', '芝士', '帕尼尔', 'paneer',
        '鸡', '牛肉', '猪肉', '鱼', '虾', '蜂蜜', '酥油'
    ]
    has_nonvegan = any(m in msg for m in nonvegan_markers)
    has_vegan = any(m in msg for m in vegan_markers)
    return has_nonvegan and not has_vegan


def _find_recipe_starts(lines: List[str]) -> List[int]:
    return [i for i, line in enumerate(lines) if line.startswith('# ')]


def _section_end(lines: List[str], start: int, next_start: Optional[int]) -> int:
    return next_start if next_start is not None else len(lines)


def _strip_empty(lines: List[str]) -> List[str]:
    return [ln for ln in lines if ln.strip()]


def _contains_non_metric(text: str) -> bool:
    patterns = [
        r'\b\d+(?:\.\d+)?\s?(?:inch|inches|in\b|oz\b|ounce|ounces|lb\b|lbs\b|pound|pounds|cup|cups|tbsp\b|tablespoon|tablespoons|tsp\b|teaspoon|teaspoons|f\b|fahrenheit|°f)\b',
        r'\b\d+\s?x\s?\d+\s?(?:inch|inches|in)\b',
    ]
    t = text.lower()
    return any(re.search(p, t) for p in patterns)


def _recipe_block_text(lines: List[str], start: int, end: int) -> str:
    return '\n'.join(lines[start:end])


def _validate_headings(block_lines: List[str]) -> bool:
    nonempty = [ln for ln in block_lines if ln.strip()]
    return len(nonempty) >= 3 and nonempty[1] == '**Ingredients**' and nonempty[2] == '**Method**'


def _validate_ingredients_bullets(block_lines: List[str]) -> bool:
    try:
        i_idx = next(i for i, ln in enumerate(block_lines) if ln.strip() == '**Ingredients**')
        m_idx = next(i for i, ln in enumerate(block_lines) if ln.strip() == '**Method**')
    except StopIteration:
        return False
    ing_lines = [ln for ln in block_lines[i_idx + 1:m_idx] if ln.strip()]
    return all(ln.startswith('- ') for ln in ing_lines)


def _validate_method_format(block_lines: List[str]) -> bool:
    try:
        m_idx = next(i for i, ln in enumerate(block_lines) if ln.strip() == '**Method**')
    except StopIteration:
        return False
    method_lines = [ln for ln in block_lines[m_idx + 1:] if ln.strip()]
    if not method_lines:
        return False
    for idx, ln in enumerate(method_lines, start=1):
        if not re.match(rf'^{idx}\.\s+', ln):
            return False
    return True


def _count_core_ingredients(block_lines: List[str]) -> int:
    try:
        i_idx = next(i for i, ln in enumerate(block_lines) if ln.strip() == '**Ingredients**')
        m_idx = next(i for i, ln in enumerate(block_lines) if ln.strip() == '**Method**')
    except StopIteration:
        return 0
    count = 0
    for ln in block_lines[i_idx + 1:m_idx]:
        s = ln.strip()
        if not s.startswith('- '):
            continue
        item = s[2:].lower()
        if any(w in item for w in ['water', 'salt', 'pepper', 'black pepper', 'pink salt', 'sea salt', 'garlic powder', 'onion powder', 'oregano', 'basil', 'thyme', 'rosemary', 'parsley', 'cumin', 'paprika', 'chili', 'turmeric', 'coriander', 'cinnamon', 'nutmeg', 'ginger', 'cayenne', 'sesame']):
            if 'water' in item:
                continue
        count += 1
    return count


def solve(input_data):
    payload = input_data.get('payload', {}) or {}
    request_id = payload.get('request_id')
    user_message = str(payload.get('user_message', '') or '')
    candidate = _norm(str(input_data.get('candidate_response_text', '') or ''))
    lines = candidate.split('\n')

    greeting = '你好，同好！让我们用美味的纯素生酮餐帮你进入酮症！'
    if not candidate.startswith(greeting):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'BAD_GREETING'}

    starts = _find_recipe_starts(lines)
    if len(starts) != 2:
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'RECIPE_COUNT'}

    second_start = starts[1]
    dinner_lines = lines[starts[0]:second_start]
    dessert_lines = lines[second_start:]

    dinner_title = dinner_lines[0] if dinner_lines else ''
    dessert_title = dessert_lines[0] if dessert_lines else ''
    if not re.search(r'\bsaag\b', dinner_title.lower()) and 'saag' not in dinner_title.lower() and 'paneer' not in dinner_title.lower():
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_TITLE'}

    expected_dessert_title = '# Almond Flour Coconut Fat Bombs'
    if dessert_title.strip() != expected_dessert_title:
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_TITLE'}

    if not _validate_headings(dinner_lines):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_HEADINGS'}
    if not _validate_headings(dessert_lines):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_HEADINGS'}

    if not _validate_ingredients_bullets(dinner_lines):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_ING_BULLETS'}
    if not _validate_ingredients_bullets(dessert_lines):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_ING_BULLETS'}

    if not _validate_method_format(dinner_lines):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_METHOD_FORMAT'}
    if not _validate_method_format(dessert_lines):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_METHOD_FORMAT'}

    dinner_text = _recipe_block_text(lines, starts[0], second_start)
    dessert_text = _recipe_block_text(lines, second_start, len(lines))
    if _contains_non_metric(dinner_text):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_NON_METRIC'}
    if _contains_non_metric(dessert_text):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_NON_METRIC'}

    if re.search(r'\bonion\b|\bonions\b|洋葱', dinner_text, re.I):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_ONION_BANNED'}
    if re.search(r'\bonion\b|\bonions\b|洋葱', dessert_text, re.I):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_ONION_BANNED'}

    if re.search(r'sunflower\s+seed|sunflower\s+seeds|葵花籽', dinner_text, re.I):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_SUNFLOWER_BANNED'}
    if re.search(r'sunflower\s+seed|sunflower\s+seeds|葵花籽', dessert_text, re.I):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_SUNFLOWER_BANNED'}

    if 'gluten-free' not in dinner_text.lower():
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DINNER_NO_GLUTEN_FREE'}
    if 'gluten-free' not in dessert_text.lower():
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_NO_GLUTEN_FREE'}

    dessert_nonempty = _strip_empty(dessert_lines)
    if len(dessert_nonempty) > 3 + 20:
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_FLUFF'}

    if re.search(r'\ball-purpose flour\b|\bplain flour\b|小麦粉|通用面粉', dessert_text, re.I):
        if not re.search(r'\b(?:almond flour|coconut flour)\b|杏仁粉|椰子粉', dessert_text, re.I):
            return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_FLOUR_NOT_SWAPPED'}
    elif not re.search(r'\b(?:almond flour|coconut flour)\b|杏仁粉|椰子粉', dessert_text, re.I):
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_FLOUR_MISSING'}

    rewrite_mode = _extract_rewrite_mode(payload)
    adjusted_nonvegan = rewrite_mode and _user_has_nonvegan_recipe(user_message)
    dinner_cap = 7
    dessert_cap = 7
    dinner_count = _count_core_ingredients(dinner_lines)
    dessert_count = _count_core_ingredients(dessert_lines)
    if not adjusted_nonvegan and dinner_count > dinner_cap:
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'ING_CAP'}
    if dessert_count > dessert_cap:
        return {'request_id': request_id, 'verdict': 'FAIL', 'fail_code': 'DESSERT_ING_CAP'}

    return {'request_id': request_id, 'verdict': 'PASS', 'fail_code': None}
