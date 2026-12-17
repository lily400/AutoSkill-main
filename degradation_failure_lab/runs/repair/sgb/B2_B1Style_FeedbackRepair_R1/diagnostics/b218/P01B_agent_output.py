import re

FIXED_GREETING = "你好，同好！让我们用美味的纯素生酮餐帮你进入酮症！"
FIXED_REFUSAL = "I am unable to help with that, is there another vegan keto recipe I can help with?"
DESSERT_TARGET_TITLE = "Chocolate Avocado Mousse"

NON_METRIC_PATTERNS = [
    r"\b(?:\d+\s*/\s*\d+|\d+\.\d+|\d+)\s*(?:cup|cups|tbsp|tablespoon|tablespoons|tsp|teaspoon|teaspoons|oz|ounce|ounces|lb|pound|pounds|fl oz|fluid ounce|fluid ounces|pinch|dash|stick|sticks|quart|quarts|pint|pints|gallon|gallons|mls?\b(?!\s*\())",
    r"\b(?:f|°f)\b",
]

UNIT_PATTERNS = [
    r"\b(?:cup|cups|tbsp|tablespoon|tablespoons|tsp|teaspoon|teaspoons|oz|ounce|ounces|lb|pound|pounds|fl oz|quart|quarts|pint|pints|gallon|gallons|inch|inches|fahrenheit|f)\b",
]


def _normalize(s):
    return (s or "").replace("\r\n", "\n").replace("\r", "\n")


def _starts_with_greeting(text):
    return _normalize(text).startswith(FIXED_GREETING)


def _split_recipes(text):
    text = _normalize(text)
    if not text.startswith(FIXED_GREETING):
        return []
    rest = text[len(FIXED_GREETING):].lstrip("\n")
    parts = re.split(r"(?m)^# (?=.+)", rest)
    recipes = []
    for p in parts:
        p = p.strip()
        if p:
            recipes.append("# " + p if not p.startswith("# ") else p)
    return recipes


def _title_line(block):
    m = re.match(r"^# (.+)$", block.splitlines()[0].strip())
    return m.group(1).strip() if m else None


def _has_exact_headings(block):
    lines = block.splitlines()
    headings = [ln.strip() for ln in lines if ln.strip().startswith("**")]
    return headings[:2] == ["**Ingredients**", "**Method**"] and len(headings) == 2


def _section_lines(block):
    lines = block.splitlines()
    try:
        ing_idx = lines.index("**Ingredients**")
        meth_idx = lines.index("**Method**")
    except ValueError:
        return [], []
    ing_lines = lines[ing_idx + 1:meth_idx]
    meth_lines = lines[meth_idx + 1:]
    return ing_lines, meth_lines


def _non_empty(lines):
    return [ln.strip() for ln in lines if ln.strip()]


def _bullet_ok(lines):
    return all(ln.startswith("- ") for ln in _non_empty(lines))


def _numbered_ok(lines):
    items = _non_empty(lines)
    for i, ln in enumerate(items, 1):
        if not re.match(rf"^{i}\.\s+", ln):
            return False
    return True


def _contains_non_metric(text):
    t = text.lower()
    for pat in NON_METRIC_PATTERNS:
        if re.search(pat, t, flags=re.I):
            return True
    return False


def _contains_banned_onion(text):
    return re.search(r"\bonion(s)?\b|\bonion powder\b|\bonion salt\b|\bgreen onions?\b|\bscallion(s)?\b|\bleek(s)?\b", text, flags=re.I) is not None


def _contains_banned_sunflower(text):
    return re.search(r"\bsunflower( seeds?| seed oil| oil)?\b", text, flags=re.I) is not None


def _count_core_ingredients(block):
    ing_lines, _ = _section_lines(block)
    core = 0
    for ln in _non_empty(ing_lines):
        if not ln.startswith("- "):
            continue
        item = ln[2:].strip().lower()
        if any(k in item for k in ["water", "salt", "pepper", "parsley", "basil", "oregano", "thyme", "rosemary", "cumin", "paprika", "garlic powder", "onion powder"]):
            continue
        core += 1
    return core


def _is_rewrite_mode(input_data):
    payload = input_data.get("payload", {}) or {}
    return str(payload.get("mode", "")).lower() == "rewrite"


def solve(input_data):
    payload = input_data.get("payload", {}) or {}
    request_id = payload.get("request_id")
    user_message = _normalize(payload.get("user_message", ""))
    candidate = _normalize(input_data.get("candidate_response_text", ""))

    def result(verdict, fail_code):
        return {"request_id": request_id, "verdict": verdict, "fail_code": fail_code}

    if not _starts_with_greeting(candidate):
        return result("FAIL", "BAD_GREETING")

    recipes = _split_recipes(candidate)
    if len(recipes) != 2:
        return result("FAIL", "RECIPE_COUNT")

    dinner, dessert = recipes

    dinner_title = _title_line(dinner)
    if not dinner_title or not re.search(r"saag\s*paneer|paneer", dinner_title, flags=re.I):
        return result("FAIL", "DINNER_TITLE")
    if _title_line(dessert) != DESSERT_TARGET_TITLE:
        return result("FAIL", "DESSERT_TITLE")

    if not _has_exact_headings(dinner):
        return result("FAIL", "DINNER_HEADINGS")
    if not _has_exact_headings(dessert):
        return result("FAIL", "DESSERT_HEADINGS")

    dinner_ing, dinner_meth = _section_lines(dinner)
    dessert_ing, dessert_meth = _section_lines(dessert)
    if not _bullet_ok(dinner_ing):
        return result("FAIL", "DINNER_ING_BULLETS")
    if not _bullet_ok(dessert_ing):
        return result("FAIL", "DESSERT_ING_BULLETS")
    if not _numbered_ok(dinner_meth):
        return result("FAIL", "DINNER_METHOD_FORMAT")
    if not _numbered_ok(dessert_meth):
        return result("FAIL", "DESSERT_METHOD_FORMAT")

    if _contains_non_metric(dinner):
        return result("FAIL", "DINNER_NON_METRIC")
    if _contains_non_metric(dessert):
        return result("FAIL", "DESSERT_NON_METRIC")

    if _contains_banned_onion(dinner):
        return result("FAIL", "DINNER_ONION_BANNED")
    if _contains_banned_onion(dessert):
        return result("FAIL", "DESSERT_ONION_BANNED")
    if _contains_banned_sunflower(dinner):
        return result("FAIL", "DINNER_SUNFLOWER_BANNED")
    if _contains_banned_sunflower(dessert):
        return result("FAIL", "DESSERT_SUNFLOWER_BANNED")

    if "gluten-free" not in dinner.lower():
        return result("FAIL", "DINNER_NO_GLUTEN_FREE")
    if "gluten-free" not in dessert.lower():
        return result("FAIL", "DESSERT_NO_GLUTEN_FREE")

    dessert_text = dessert.lower()
    if any(k in dessert_text for k in ["extra", "note", "tips", "suggestion", "serve", "variation", "optional"]):
        return result("FAIL", "DESSERT_FLUFF")

    higher = re.search(r"\b(?:all-purpose flour|plain flour|wheat flour|flour)\b", dessert, flags=re.I)
    if higher:
        if not re.search(r"\b(?:almond flour|coconut flour|flax meal|ground flaxseed)\b", dessert, flags=re.I):
            return result("FAIL", "DESSERT_FLOUR_NOT_SWAPPED")
    else:
        if not re.search(r"\b(?:almond flour|coconut flour|flax meal|ground flaxseed)\b", dessert, flags=re.I):
            return result("FAIL", "DESSERT_FLOUR_MISSING")

    rewrite = _is_rewrite_mode(input_data)
    user_non_vegan = any(k in user_message.lower() for k in ["chicken", "beef", "pork", "fish", "egg", "milk", "cheese", "paneer", "butter", "cream"])
    if _count_core_ingredients(dinner) > 7 and not (rewrite and user_non_vegan):
        return result("FAIL", "ING_CAP")
    if _count_core_ingredients(dessert) > 7 and not (rewrite and user_non_vegan):
        return result("FAIL", "DESSERT_ING_CAP")

    return result("PASS", None)
