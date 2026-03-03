from __future__ import annotations

import json

from kcp.util.vocab import effective_choices, parse_custom_terms, pick_token, vocab_choices, vocab_keys


class KCP_CharacterForge:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "archetype": (vocab_choices("character", "archetype", randomizable=True),),
                "age_band": (vocab_choices("character", "age_band", randomizable=True),),
                "skin_tone": (vocab_choices("character", "skin_tone", randomizable=True),),
                "hair_color": (vocab_choices("character", "hair_color", randomizable=True),),
                "hair_style": (vocab_choices("character", "hair_style", randomizable=True),),
                "eye_color": (vocab_choices("character", "eye_color", randomizable=True),),
                "wardrobe": (vocab_choices("character", "wardrobe", randomizable=True),),
                "accessory": (vocab_choices("character", "accessory", randomizable=True),),
                "body_type": (vocab_choices("character", "body_type", randomizable=True),),
                "style_preset": (vocab_choices("character", "style_preset", randomizable=True),),
                "quality_level": (vocab_choices("character", "quality_level", randomizable=False, semantic_quality=True),),
                "custom_field": (["(none)"] + vocab_keys("character"),),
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

    def run(self, archetype, age_band, skin_tone, hair_color, hair_style, eye_color, wardrobe, accessory, body_type, style_preset, quality_level, custom_field="(none)", custom_mode="off", custom_terms="", seed=0, reroll=0, freeform_addon=""):
        custom_field = "" if custom_field == "(none)" else custom_field
        custom_list = parse_custom_terms(custom_terms)

        fields = {
            "archetype": (archetype, effective_choices(vocab_choices("character", "archetype", randomizable=True), custom_field=custom_field, field_key="archetype", custom_mode=custom_mode, custom_terms=custom_list)),
            "age_band": (age_band, effective_choices(vocab_choices("character", "age_band", randomizable=True), custom_field=custom_field, field_key="age_band", custom_mode=custom_mode, custom_terms=custom_list)),
            "skin_tone": (skin_tone, effective_choices(vocab_choices("character", "skin_tone", randomizable=True), custom_field=custom_field, field_key="skin_tone", custom_mode=custom_mode, custom_terms=custom_list)),
            "hair_color": (hair_color, effective_choices(vocab_choices("character", "hair_color", randomizable=True), custom_field=custom_field, field_key="hair_color", custom_mode=custom_mode, custom_terms=custom_list)),
            "hair_style": (hair_style, effective_choices(vocab_choices("character", "hair_style", randomizable=True), custom_field=custom_field, field_key="hair_style", custom_mode=custom_mode, custom_terms=custom_list)),
            "eye_color": (eye_color, effective_choices(vocab_choices("character", "eye_color", randomizable=True), custom_field=custom_field, field_key="eye_color", custom_mode=custom_mode, custom_terms=custom_list)),
            "wardrobe": (wardrobe, effective_choices(vocab_choices("character", "wardrobe", randomizable=True), custom_field=custom_field, field_key="wardrobe", custom_mode=custom_mode, custom_terms=custom_list)),
            "accessory": (accessory, effective_choices(vocab_choices("character", "accessory", randomizable=True), custom_field=custom_field, field_key="accessory", custom_mode=custom_mode, custom_terms=custom_list)),
            "body_type": (body_type, effective_choices(vocab_choices("character", "body_type", randomizable=True), custom_field=custom_field, field_key="body_type", custom_mode=custom_mode, custom_terms=custom_list)),
            "style_preset": (style_preset, effective_choices(vocab_choices("character", "style_preset", randomizable=True), custom_field=custom_field, field_key="style_preset", custom_mode=custom_mode, custom_terms=custom_list)),
        }

        tokens = {k: pick_token(v[0], v[1], seed, reroll, k) for k, v in fields.items()}
        tokens["quality_level"] = quality_level
        tokens["seed"] = int(seed)
        tokens["reroll"] = int(reroll)

        positive_lines = [
            f"{tokens['archetype']}, {tokens['age_band']}, {tokens['body_type']} build, {tokens['skin_tone']} skin, {tokens['hair_color']} {tokens['hair_style']} hair, {tokens['eye_color']} eyes",
            f"wearing {tokens['wardrobe']}, with {tokens['accessory']}",
            "calm confident expression, natural relaxed pose",
        ]
        if tokens["style_preset"]:
            positive_lines.append(tokens["style_preset"])
        positive_lines.append({"minimal": "clean composition", "normal": "clean composition, coherent details", "high": "clean composition, coherent details, high fidelity textures"}[quality_level])

        addon = (freeform_addon or "").strip()
        if addon:
            positive_lines.append(addon)
        positive_fragment = "\n".join([x for x in positive_lines if x.strip()])

        suggested_name = f"{(tokens['archetype'] or 'character').replace(' ', '_')}"
        description = f"{tokens['archetype']} character"
        tags_csv = ",".join(["character", (tokens["archetype"] or "character").replace(" ", "-"), (tokens["style_preset"] or "unstyled").replace(" ", "-")])

        json_fields = {
            "format_version": "1.0",
            "asset_type": "character",
            "display": {"name": suggested_name, "description": description},
            "invariants": {"provenance": {"node": "KCP_CharacterForge", "version": "2", "seed": int(seed), "reroll": int(reroll)}},
            "variables": {"forge_inputs": tokens, "custom": {"field": custom_field, "mode": custom_mode, "terms": custom_list}},
            "prompt": {"positive_fragment": positive_fragment, "negative_fragment": "", "tokens": tokens},
        }
        return ("character", suggested_name, description, positive_fragment, json.dumps(json_fields), tags_csv)
