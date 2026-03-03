from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import random


def _pack_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _merge_vocab(base: dict, override: dict) -> dict:
    out = json.loads(json.dumps(base))
    for section, section_val in override.items():
        if not isinstance(section_val, dict):
            continue
        out.setdefault(section, {})
        if not isinstance(out[section], dict):
            out[section] = {}
        for key, val in section_val.items():
            if isinstance(val, list):
                out[section][key] = [str(x) for x in val]
            elif isinstance(val, dict):
                if "extend" in val and isinstance(val["extend"], list):
                    cur = out[section].get(key, [])
                    if not isinstance(cur, list):
                        cur = []
                    out[section][key] = [str(x) for x in cur] + [str(x) for x in val["extend"]]
    return out


def _sort_choices(values: list[str], random_first: bool = True, semantic_order: list[str] | None = None) -> list[str]:
    uniq = []
    seen = set()
    for v in values:
        s = str(v).strip()
        if s and s not in seen:
            seen.add(s)
            uniq.append(s)

    if semantic_order is not None:
        sem = [x for x in semantic_order if x in uniq]
        rest = sorted([x for x in uniq if x not in set(sem)], key=lambda x: x.lower())
        return sem + rest

    has_random = "(random)" in uniq
    body = [x for x in uniq if x != "(random)"]
    body = sorted(body, key=lambda x: x.lower())
    if random_first and has_random:
        return ["(random)"] + body
    return body


def load_vocab() -> dict:
    root = _pack_root()
    defaults = _load_json(root / "kcp" / "vocab" / "defaults.json")
    override = _load_json(root / "kcp_vocab.json")
    return _merge_vocab(defaults, override)


def vocab_keys(section: str) -> list[str]:
    vocab = load_vocab()
    sec = vocab.get(section, {}) if isinstance(vocab, dict) else {}
    if not isinstance(sec, dict):
        return []
    return sorted([str(k) for k in sec.keys()], key=lambda x: x.lower())


def vocab_choices(section: str, key: str, *, randomizable: bool = True, semantic_quality: bool = False) -> list[str]:
    vocab = load_vocab()
    sec = vocab.get(section, {}) if isinstance(vocab, dict) else {}
    vals = sec.get(key, []) if isinstance(sec, dict) else []
    vals = [str(x) for x in vals] if isinstance(vals, list) else []
    if randomizable and "(random)" not in vals:
        vals = ["(random)"] + vals
    sem = ["minimal", "normal", "high"] if semantic_quality else None
    return _sort_choices(vals, random_first=True, semantic_order=sem)


def parse_custom_terms(text: str) -> list[str]:
    raw = str(text or "").replace("\n", ",").split(",")
    return [x.strip() for x in raw if x.strip()]


def effective_choices(base: list[str], *, custom_field: str, field_key: str, custom_mode: str, custom_terms: list[str], semantic_quality: bool = False) -> list[str]:
    values = list(base)
    if custom_mode != "off" and custom_field == field_key and custom_terms:
        if custom_mode == "replace":
            values = ["(random)"] + custom_terms
        else:
            values = values + custom_terms
    sem = ["minimal", "normal", "high"] if semantic_quality else None
    return _sort_choices(values, random_first=True, semantic_order=sem)


def pick_token(selected: str, choices: list[str], seed: int, reroll: int, field_name: str) -> str:
    if selected == "(none)":
        return ""
    if selected != "(random)":
        return selected
    pool = [x for x in choices if x not in {"(random)", "(none)"}]
    if not pool:
        return ""
    key = f"{int(seed)}::{int(reroll)}::{field_name}".encode("utf-8")
    digest = sha256(key).hexdigest()
    rng = random.Random(int(digest[:16], 16))
    return pool[rng.randrange(len(pool))]
