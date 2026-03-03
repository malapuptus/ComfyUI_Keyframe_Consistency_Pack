from __future__ import annotations

import json

from kcp.util.vocab import effective_choices, parse_custom_terms, pick_token, vocab_choices, vocab_keys


class KCP_EnvironmentForge:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "scene_type": (vocab_choices("environment", "scene_type", randomizable=True),),
                "location": (vocab_choices("environment", "location", randomizable=True),),
                "era": (vocab_choices("environment", "era", randomizable=True),),
                "time_of_day": (vocab_choices("environment", "time_of_day", randomizable=True),),
                "weather": (vocab_choices("environment", "weather", randomizable=True),),
                "mood": (vocab_choices("environment", "mood", randomizable=True),),
                "no_people": ("BOOLEAN", {"default": True}),
                "no_text_signage": ("BOOLEAN", {"default": True}),
                "style_preset": (vocab_choices("environment", "style_preset", randomizable=True),),
                "quality_level": (vocab_choices("environment", "quality_level", randomizable=False, semantic_quality=True),),
                "custom_field": (["(none)"] + vocab_keys("environment"),),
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

    def run(self, scene_type, location, era, time_of_day, weather, mood, no_people=True, no_text_signage=True, style_preset="(none)", quality_level="normal", custom_field="(none)", custom_mode="off", custom_terms="", seed=0, reroll=0, freeform_addon=""):
        custom_field = "" if custom_field == "(none)" else custom_field
        custom_list = parse_custom_terms(custom_terms)
        fields = {
            "scene_type": (scene_type, effective_choices(vocab_choices("environment", "scene_type", randomizable=True), custom_field=custom_field, field_key="scene_type", custom_mode=custom_mode, custom_terms=custom_list)),
            "location": (location, effective_choices(vocab_choices("environment", "location", randomizable=True), custom_field=custom_field, field_key="location", custom_mode=custom_mode, custom_terms=custom_list)),
            "era": (era, effective_choices(vocab_choices("environment", "era", randomizable=True), custom_field=custom_field, field_key="era", custom_mode=custom_mode, custom_terms=custom_list)),
            "time_of_day": (time_of_day, effective_choices(vocab_choices("environment", "time_of_day", randomizable=True), custom_field=custom_field, field_key="time_of_day", custom_mode=custom_mode, custom_terms=custom_list)),
            "weather": (weather, effective_choices(vocab_choices("environment", "weather", randomizable=True), custom_field=custom_field, field_key="weather", custom_mode=custom_mode, custom_terms=custom_list)),
            "mood": (mood, effective_choices(vocab_choices("environment", "mood", randomizable=True), custom_field=custom_field, field_key="mood", custom_mode=custom_mode, custom_terms=custom_list)),
            "style_preset": (style_preset, effective_choices(vocab_choices("environment", "style_preset", randomizable=True), custom_field=custom_field, field_key="style_preset", custom_mode=custom_mode, custom_terms=custom_list)),
        }
        tokens = {k: pick_token(v[0], v[1], seed, reroll, k) for k, v in fields.items()}
        tokens.update({"quality_level": quality_level, "no_people": bool(no_people), "no_text_signage": bool(no_text_signage), "seed": int(seed), "reroll": int(reroll)})

        positive_lines = [
            f"{tokens['scene_type']} {tokens['location']}, {tokens['era']}",
            f"{tokens['time_of_day']}, {tokens['weather']} weather",
            f"{tokens['mood']} atmosphere",
        ]
        if tokens["style_preset"]:
            positive_lines.append(tokens["style_preset"])
        positive_lines.append({"minimal": "clean plate composition", "normal": "clean plate composition, coherent detail", "high": "clean plate composition, coherent detail, high fidelity textures"}[quality_level])
        if bool(no_people):
            positive_lines.append("empty scene, no people")
        if bool(no_text_signage):
            positive_lines.append("blank surfaces, no signage, no readable text")
        addon = (freeform_addon or "").strip()
        if addon:
            positive_lines.append(addon)
        positive_fragment = "\n".join([x for x in positive_lines if x.strip()])

        suggested_name = f"{tokens['scene_type']}_{tokens['location'].replace(' ', '_')}"
        description = f"{tokens['scene_type']} plate: {tokens['location']}"
        tags_csv = ",".join(["environment", tokens["scene_type"], tokens["mood"]])

        json_fields = {
            "format_version": "1.0",
            "asset_type": "environment",
            "display": {"name": suggested_name, "description": description},
            "invariants": {"provenance": {"node": "KCP_EnvironmentForge", "version": "2", "seed": int(seed), "reroll": int(reroll)}},
            "variables": {"forge_inputs": tokens, "custom": {"field": custom_field, "mode": custom_mode, "terms": custom_list}},
            "prompt": {"positive_fragment": positive_fragment, "negative_fragment": "", "tokens": tokens},
        }
        return ("environment", suggested_name, description, positive_fragment, json.dumps(json_fields), tags_csv)
