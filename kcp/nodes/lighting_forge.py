from __future__ import annotations

import json

from kcp.util.vocab import effective_choices, parse_custom_terms, pick_token, vocab_choices, vocab_keys


class KCP_LightingForge:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"setup": (vocab_choices("lighting", "setup", randomizable=True),), "direction": (vocab_choices("lighting", "direction", randomizable=True),), "quality": (vocab_choices("lighting", "quality", randomizable=True),), "color_temp": (vocab_choices("lighting", "color_temp", randomizable=True),), "practicals": (vocab_choices("lighting", "practicals", randomizable=True),), "custom_field": (["(none)"] + vocab_keys("lighting"),), "custom_mode": (["off", "extend", "replace"],), "custom_terms": ("STRING", {"multiline": True, "default": ""}), "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "randomize"}), "reroll": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "increment"}), "freeform_addon": ("STRING", {"multiline": True, "default": ""})}}

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("asset_type", "suggested_name", "description", "positive_fragment", "json_fields", "tags_csv")
    FUNCTION = "run"
    CATEGORY = "KCP"

    def run(self, setup, direction, quality, color_temp, practicals, custom_field="(none)", custom_mode="off", custom_terms="", seed=0, reroll=0, freeform_addon=""):
        custom_field = "" if custom_field == "(none)" else custom_field
        custom_list = parse_custom_terms(custom_terms)
        base = {"setup": setup, "direction": direction, "quality": quality, "color_temp": color_temp, "practicals": practicals}
        fields = {k: (v, effective_choices(vocab_choices("lighting", k, randomizable=True), custom_field=custom_field, field_key=k, custom_mode=custom_mode, custom_terms=custom_list)) for k, v in base.items()}
        tokens = {k: pick_token(v[0], v[1], seed, reroll, k) for k, v in fields.items()}
        tokens.update({"seed": int(seed), "reroll": int(reroll)})
        positive_fragment = "\n".join([tokens["setup"], tokens["direction"], tokens["quality"], tokens["color_temp"], tokens["practicals"]] + ([freeform_addon.strip()] if str(freeform_addon).strip() else []))
        name = f"lighting_{tokens['setup'].replace(' ', '_')}"
        jf = {"format_version": "1.0", "asset_type": "lighting", "display": {"name": name, "description": "lighting fragment"}, "invariants": {"provenance": {"node": "KCP_LightingForge", "version": "1", "seed": int(seed), "reroll": int(reroll)}}, "variables": {"forge_inputs": tokens}, "prompt": {"positive_fragment": positive_fragment, "negative_fragment": "", "tokens": tokens}}
        return ("lighting", name, "lighting fragment", positive_fragment, json.dumps(jf), ",".join(["lighting", tokens["setup"].replace(" ", "-")]))
