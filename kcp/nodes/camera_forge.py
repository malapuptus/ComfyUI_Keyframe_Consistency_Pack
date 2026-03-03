from __future__ import annotations

import json

from kcp.util.vocab import effective_choices, parse_custom_terms, pick_token, vocab_choices, vocab_keys


class KCP_CameraForge:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "shot_type": (vocab_choices("camera", "shot_type", randomizable=True),),
                "angle": (vocab_choices("camera", "angle", randomizable=True),),
                "lens": (vocab_choices("camera", "lens", randomizable=True),),
                "movement": (vocab_choices("camera", "movement", randomizable=True),),
                "focus": (vocab_choices("camera", "focus", randomizable=True),),
                "custom_field": (["(none)"] + vocab_keys("camera"),),
                "custom_mode": (["off", "extend", "replace"],),
                "custom_terms": ("STRING", {"multiline": True, "default": ""}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "randomize"}),
                "reroll": ("INT", {"default": 0, "min": 0, "max": 2147483647, "control_after_generate": "increment"}),
                "freeform_addon": ("STRING", {"multiline": True, "default": ""}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("asset_type", "suggested_name", "description", "positive_fragment", "json_fields", "tags_csv")
    FUNCTION = "run"
    CATEGORY = "KCP"

    def run(self, shot_type, angle, lens, movement, focus, custom_field="(none)", custom_mode="off", custom_terms="", seed=0, reroll=0, freeform_addon=""):
        custom_field = "" if custom_field == "(none)" else custom_field
        custom_list = parse_custom_terms(custom_terms)
        fields = {k: (v, effective_choices(vocab_choices("camera", k, randomizable=True), custom_field=custom_field, field_key=k, custom_mode=custom_mode, custom_terms=custom_list)) for k, v in {"shot_type": shot_type, "angle": angle, "lens": lens, "movement": movement, "focus": focus}.items()}
        tokens = {k: pick_token(v[0], v[1], seed, reroll, k) for k, v in fields.items()}
        tokens.update({"seed": int(seed), "reroll": int(reroll)})
        positive_fragment = "\n".join([f"{tokens['shot_type']}", f"{tokens['angle']}", f"{tokens['lens']}", f"{tokens['movement']}", f"{tokens['focus']}"] + ([freeform_addon.strip()] if str(freeform_addon).strip() else []))
        name = f"camera_{tokens['shot_type'].replace(' ', '_')}"
        json_fields = {"format_version": "1.0", "asset_type": "camera", "display": {"name": name, "description": "camera fragment"}, "invariants": {"provenance": {"node": "KCP_CameraForge", "version": "1", "seed": int(seed), "reroll": int(reroll)}}, "variables": {"forge_inputs": tokens}, "prompt": {"positive_fragment": positive_fragment, "negative_fragment": "", "tokens": tokens}}
        return ("camera", name, "camera fragment", positive_fragment, json.dumps(json_fields), ",".join(["camera", tokens["shot_type"].replace(" ", "-")]))
