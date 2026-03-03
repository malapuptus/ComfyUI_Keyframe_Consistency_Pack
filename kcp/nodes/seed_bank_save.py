from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

from kcp.db.paths import normalize_db_path, with_projectinit_db_path_tip
from kcp.db.repo import connect


def _parse_picked_indexes(value: str) -> list[int]:
    out: set[int] = set()
    for part in (value or "").split(","):
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            a_str, b_str = p.split("-", 1)
            a = int(a_str.strip())
            b = int(b_str.strip())
            lo, hi = (a, b) if a <= b else (b, a)
            for i in range(lo, hi + 1):
                out.add(i)
        else:
            out.add(int(p))
    return sorted(out)


class KCP_SeedBankSave:
    INPUT_IS_LIST = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "db_path": ("STRING", {"default": "output/kcp/db/kcp.sqlite"}),
                "seeds": ("INT",),
                "picked_indexes_0based": ("STRING", {"default": "0", "multiline": False}),
                "tags_csv": ("STRING", {"default": "", "multiline": False}),
                "note": ("STRING", {"default": "", "multiline": True}),
                "dedupe_mode": (["seed_plus_context", "seed_only"],),
            }
        }

    RETURN_TYPES = ("INT", "INT", "INT", "STRING")
    RETURN_NAMES = ("picked_seeds", "saved_count", "skipped_count", "summary")
    OUTPUT_IS_LIST = (True, False, False, False)
    FUNCTION = "run"
    CATEGORY = "KCP"

    def run(self, db_path, seeds, picked_indexes_0based, tags_csv, note, dedupe_mode):
        def _scalar(v):
            if isinstance(v, list):
                return v[0] if v else ""
            return v

        db_path = _scalar(db_path)
        picked_indexes_0based = _scalar(picked_indexes_0based)
        tags_csv = _scalar(tags_csv)
        note = _scalar(note)
        dedupe_mode = _scalar(dedupe_mode)

        seed_values = seeds if isinstance(seeds, list) else [seeds]
        if len(seed_values) == 1 and isinstance(seed_values[0], list):
            seed_values = seed_values[0]
        seed_list = [int(s) for s in (seed_values or [])]
        indexes = _parse_picked_indexes(str(picked_indexes_0based))

        if len(seed_list) > 0:
            valid_range = f"0..{len(seed_list) - 1}"
        else:
            valid_range = "NONE"
        oob = [i for i in indexes if i < 0 or i >= len(seed_list)]
        if oob:
            return (
                [],
                0,
                len(oob),
                json.dumps(
                    {
                        "code": "kcp_seedbank_index_oob",
                        "oob_indexes": oob,
                        "seed_count": len(seed_list),
                        "valid_indexes": valid_range,
                        "hint": "picked_indexes_0based expects zero-based indexes (for 5 seeds use 0..4)",
                    }
                ),
            )

        context_obj = {"tags_csv": str(tags_csv or ""), "note": str(note or "")}
        prompt_hash = sha256("".encode("utf-8")).hexdigest()
        base_context_hash = sha256(json.dumps(context_obj, sort_keys=True).encode("utf-8")).hexdigest()
        picked_seeds = [seed_list[i] for i in indexes]

        rows = []
        for seed in picked_seeds:
            context_hash = "" if dedupe_mode == "seed_only" else base_context_hash
            rows.append(
                (
                    int(seed),
                    prompt_hash,
                    context_hash,
                    "",
                    "",
                    "",
                    20,
                    7.0,
                    1024,
                    1024,
                    "",
                    "",
                    str(tags_csv or ""),
                    str(note or ""),
                    json.dumps(context_obj, sort_keys=True),
                )
            )

        saved_count = 0
        skipped_count = 0
        try:
            dbp = normalize_db_path(str(db_path))
        except Exception as e:
            raise with_projectinit_db_path_tip(str(db_path), e) from e

        conn = connect(Path(dbp))
        try:
            conn.execute("BEGIN")
            for row in rows:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO seed_bank_entry (
                        seed, created_at, prompt_hash, context_hash,
                        checkpoint, sampler, scheduler, steps, cfg, width, height,
                        positive_prompt, negative_prompt, tags_csv, note, context_json
                    ) VALUES (?, strftime('%s','now')*1000, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    row,
                )
                if cur.rowcount == 1:
                    saved_count += 1
                else:
                    skipped_count += 1
            conn.commit()
        except Exception as e:
            conn.rollback()
            return (picked_seeds, 0, len(picked_seeds), json.dumps({"code": "kcp_seedbank_save_failed", "error": str(e)}))
        finally:
            conn.close()

        summary = {
            "picked": len(picked_seeds),
            "saved_count": saved_count,
            "skipped_count": skipped_count,
            "dedupe_mode": dedupe_mode,
            "valid_indexes": valid_range,
        }
        return (picked_seeds, saved_count, skipped_count, json.dumps(summary))
