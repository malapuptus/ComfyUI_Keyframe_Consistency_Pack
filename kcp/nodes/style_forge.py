from __future__ import annotations

import json

from kcp.util.vocab import effective_choices, parse_custom_terms, pick_token, vocab_choices, vocab_keys


class KCP_StyleForge:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"medium": (vocab_choices("style", "medium", randomizable=True),), "aesthetic": (vocab_choices("style", "aesthetic", randomizable=True),), "rendering": (vocab_choices("style", "rendering", randomizable=True),), "palette": (vocab_choices("style", "palette", randomizable=True),), "custom_field": (["(none)"] + vocab_keys("style"),), "custom_mode": (["off", "extend", "replace"],), "custom_terms": ("STRING", {"multiline": True, "default": ""}), "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "randomize"}), "reroll": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "increment"}), "freeform_addon": ("STRING", {"multiline": True, "default": ""})}}

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("asset_type", "suggested_name", "description", "positive_fragment", "json_fields", "tags_csv")
    FUNCTION = "run"
    CATEGORY = "KCP"

    def run(self, medium, aesthetic, rendering, palette, custom_field="(none)", custom_mode="off", custom_terms="", seed=0, reroll=0, freeform_addon=""):
        custom_field = "" if custom_field == "(none)" else custom_field
        custom_list = parse_custom_terms(custom_terms)
        base = {"medium": medium, "aesthetic": aesthetic, "rendering": rendering, "palette": palette}
        fields = {k: (v, effective_choices(vocab_choices("style", k, randomizable=True), custom_field=custom_field, field_key=k, custom_mode=custom_mode, custom_terms=custom_list)) for k, v in base.items()}
        tokens = {k: pick_token(v[0], v[1], seed, reroll, k) for k, v in fields.items()}
        tokens.update({"seed": int(seed), "reroll": int(reroll)})
        positive_fragment = "\n".join([tokens["medium"], tokens["aesthetic"], tokens["rendering"], tokens["palette"]] + ([freeform_addon.strip()] if str(freeform_addon).strip() else []))
        name = f"style_{tokens['aesthetic'].replace(' ', '_')}"
        jf = {"format_version": "1.0", "asset_type": "style", "display": {"name": name, "description": "style fragment"}, "invariants": {"provenance": {"node": "KCP_StyleForge", "version": "1", "seed": int(seed), "reroll": int(reroll)}}, "variables": {"forge_inputs": tokens}, "prompt": {"positive_fragment": positive_fragment, "negative_fragment": "", "tokens": tokens}}
        return ("style", name, "style fragment", positive_fragment, json.dumps(jf), ",".join(["style", tokens["aesthetic"].replace(" ", "-")]))
