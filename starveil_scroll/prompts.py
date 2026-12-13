"""Prompt builders, trigger tokens, and verified StarVeil-Scroll V4 presets."""

from __future__ import annotations

GUTTER_TOKENS = {
    "white": "sv_white_gutter",
    "dark": "sv_dark_gutter",
    "grad": "sv_grad_gutter",
}


def build_v4a_prompt(
    description: str,
    gutter: str = "white",
    beat: str = "start",
    tall_2screen: bool = False,
    breakout: bool = True,
    textless: bool = False,
) -> str:
    """Format a V4-A (Qwen-Image) prompt with exact trained trigger tags."""
    tags = ["sv_webtoon_scroll"]
    if tall_2screen:
        tags.append("sv_scroll_tall")
    tags.append(f"sv_scroll_{beat}")
    tags.append(GUTTER_TOKENS.get(gutter, "sv_white_gutter"))
    if breakout:
        tags.append("sv_breakout")
    if textless:
        tags.append("textless")
    return f"{', '.join(tags)}, {description.strip()}"


def build_v4b_prompt(
    description: str,
    gutter: str = "white",
    beat: str = "mid",
    breakout: bool = False,
    textless: bool = False,
) -> str:
    """Format a V4-B (Qwen-Image-Edit-2509 Dual-Control) continuation prompt."""
    tags = ["sv_scroll_continue", f"sv_scroll_{beat}", GUTTER_TOKENS.get(gutter, "sv_white_gutter")]
    if breakout:
        tags.append("sv_breakout")
    if textless:
        tags.append("textless")
    prefix = (
        "vertical 9:16 serialized mobile webtoon next-screen continuation directly below Reference 1. "
        "Keep the top overlap region of Reference 2 pixel-identical and preserve exact character appearance, "
        "outfits, lighting, and crisp slanted panel style from Reference 1 while seamlessly continuing downward"
    )
    return f"{', '.join(tags)}, {prefix}: {description.strip()}"


PRESETS = {
    "white_cafe_tall": {
        "mode": "tall",
        "gutter": "white",
        "seed": 4001,
        "has_zh": True,
        "prompt": build_v4a_prompt(
            'two-screen tall vertical serialized Korean romance webtoon scroll on pure white gutter: '
            'upper slanted cafe window panel of a brown-haired boy handing a warm scarf to a surprised girl '
            'with snow breaking right border, pure white middle gutter with staggered bubbles '
            '"外面下雪了。" and "谢谢你……", leading into lower slanted close-up panel of her blushing smile holding the scarf',
            gutter="white",
            beat="start",
            tall_2screen=True,
            breakout=True,
            textless=False,
        ),
    },
    "dark_cyber_tall": {
        "mode": "tall",
        "gutter": "dark",
        "seed": 4002,
        "has_zh": False,
        "prompt": build_v4a_prompt(
            "two-screen tall vertical serialized cyberpunk action webtoon scroll on pitch-black void: "
            "upper slanted neon rooftop chase panel of a hooded runner leaping past drones with electric blue sparks "
            "breaking border downward through pitch-black void into a razor-thin eye-slit and lower slanted fisheye "
            "climax jumping through a neon hologram billboard",
            gutter="dark",
            beat="start",
            tall_2screen=True,
            breakout=True,
            textless=True,
        ),
    },
    "grad_snow_samurai_3screen": {
        "mode": "chain",
        "gutter": "grad",
        "overlap_ratio": 0.25,
        "seed": 3003,
        "has_zh": False,
        "prompts": [
            build_v4a_prompt(
                "vertical 9:16 serialized modern samurai snow-night duel webtoon opener on deep twilight-indigo snowy gradient: "
                "crisp slanted panel of a lone dark-kimono samurai standing beneath a neon-lit wooden shrine torii in falling snow "
                "with fluttering white scarf breaking right border, and lower-right slanted detail panel of his snow-dusted hand "
                "drawing a gleaming katana slightly from its black lacquer scabbard",
                gutter="grad",
                beat="start",
                breakout=True,
                textless=True,
            ),
            build_v4b_prompt(
                "snow-night samurai duel mid-scroll on twilight-indigo snowy gradient, falling snowflakes and crimson maple leaves "
                "into a razor-thin left-flush slanted eye-slit of the samurai's focused dark eyes and lower slanted panel of a "
                "rival masked ninja leaping down from the snowy shrine roof with twin blades",
                gutter="grad",
                beat="mid",
                textless=True,
            ),
            build_v4b_prompt(
                "snow-night samurai duel climax on twilight-indigo snowy gradient, explosive slanted trapezoidal hero panel of the "
                "dark-kimono samurai flashing past the masked ninja in a blinding silver crescent sword arc bisecting falling snow "
                "and crimson leaves violently breaking past all crisp borders",
                gutter="grad",
                beat="climax",
                breakout=True,
                textless=True,
            ),
        ],
    },
    "dark_flame_knight_3screen": {
        "mode": "chain",
        "gutter": "dark",
        "overlap_ratio": 0.28,
        "seed": 3002,
        "has_zh": True,
        "prompts": [
            build_v4a_prompt(
                'vertical 9:16 serialized Solo-Leveling dark fantasy action webtoon opener on pitch-black void: '
                'razor-sharp white-bordered slanted panel of a black-armored flame knight with messy crimson hair standing '
                'inside a ruined volcanic throne hall, floating crisp white bubble "谁敢拦我？" and lower-left narrow slanted '
                'slit panel showing his gauntleted hand igniting a blazing crimson-orange greatsword blade with fiery sparks '
                'breaking out downward into the pitch-black void',
                gutter="dark",
                beat="start",
                breakout=True,
                textless=False,
            ),
            build_v4b_prompt(
                'Korean dark fantasy action webtoon mid-scroll on pitch-black void, blazing crimson fire ribbon extending '
                'continuously downward from the glowing greatsword tip past crisp white bubble "全部化为灰烬吧。" into a '
                'razor-thin right-flush slanted eye-slit of the crimson-haired knight\'s glowing golden eyes and lower slanted '
                'panel of towering iron golems shielding their faces from blinding fire',
                gutter="dark",
                beat="mid",
                textless=False,
            ),
            build_v4b_prompt(
                'Korean dark fantasy action webtoon climax on pitch-black void, colossal slanted trapezoidal panel of the '
                'crimson-haired flame knight lunging forward unleashing a cataclysmic diagonal pillar of crimson fire cleaving '
                'the iron golems in half as molten debris and raging flames violently break out past all crisp white borders, '
                'with stark white bubble "破！"',
                gutter="dark",
                beat="climax",
                breakout=True,
                textless=False,
            ),
        ],
    },
}
