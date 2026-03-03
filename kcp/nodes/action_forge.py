from __future__ import annotations

import json

from kcp.util.vocab import effective_choices, parse_custom_terms, pick_token, vocab_choices, vocab_keys


class KCP_ActionForge:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"action_main": (vocab_choices("action", "action_main", randomizable=True),), "action_detail": (vocab_choices("action", "action_detail", randomizable=True),), "emotion_tone": (vocab_choices("action", "emotion_tone", randomizable=True),), "custom_field": (["(none)"] + vocab_keys("action"),), "custom_mode": (["off", "extend", "replace"],), "custom_terms": ("STRING", {"multiline": True, "default": ""}), "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "randomize"}), "reroll": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "increment"}), "freeform_addon": ("STRING", {"multiline": True, "default": ""})}}

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("asset_type", "suggested_name", "description", "positive_fragment", "json_fields", "tags_csv")
    FUNCTION = "run"
    CATEGORY = "KCP"

    def run(self, action_main, action_detail, emotion_tone, custom_field="(none)", custom_mode="off", custom_terms="", seed=0, reroll=0, freeform_addon=""):
        custom_field = "" if custom_field == "(none)" else custom_field
        custom_list = parse_custom_terms(custom_terms)
        base = {"action_main": action_main, "action_detail": action_detail, "emotion_tone": emotion_tone}
        fields = {k: (v, effective_choices(vocab_choices("action", k, randomizable=True), custom_field=custom_field, field_key=k, custom_mode=custom_mode, custom_terms=custom_list)) for k, v in base.items()}
        tokens = {k: pick_token(v[0], v[1], seed, reroll, k) for k, v in fields.items()}
        tokens.update({"seed": int(seed), "reroll": int(reroll)})
        positive_fragment = "\n".join([tokens["action_main"], tokens["action_detail"], tokens["emotion_tone"]] + ([freeform_addon.strip()] if str(freeform_addon).strip() else []))
        name = f"action_{tokens['action_main'].replace(' ', '_')}"
        jf = {"format_version": "1.0", "asset_type": "action", "display": {"name": name, "description": "action fragment"}, "invariants": {"provenance": {"node": "KCP_ActionForge", "version": "1", "seed": int(seed), "reroll": int(reroll)}}, "variables": {"forge_inputs": tokens}, "prompt": {"positive_fragment": positive_fragment, "negative_fragment": "", "tokens": tokens}}
        return ("action", name, "action fragment", positive_fragment, json.dumps(jf), ",".join(["action", tokens["action_main"].replace(" ", "-")]))
