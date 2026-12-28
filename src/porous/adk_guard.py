"""ADK turn-local protection against silent changes to requested PSD resolution."""

import re

_WIDTH = re.compile(
    r"(?:分箱(?:宽度|宽|间隔)?|组距|bin[_ -]?width(?:_angstrom)?)\s*"
    r"(?:为|取|设为|是|of|is|=|:|：)?\s*(\d*\.?\d+)\s*(Å|Å|埃|angstroms?|nm|纳米|A\b)"
    r"|(\d*\.?\d+)\s*(Å|Å|埃|angstroms?|nm|纳米|A\b)\s*(?:的?分箱|bins?\b)",
    re.I,
)


def user_widths(text):
    for first, unit1, second, unit2 in _WIDTH.findall(text):
        value = float(first or second)
        yield value * (10 if (unit1 or unit2).lower() in ("nm", "纳米") else 1)


def protect_resolution(tool, args, tool_context):
    """Reject a changed or dropped width before any MCP call. Scope the lock to this turn."""
    if tool.name != "pore_size_distribution":
        return None
    key = "temp:porous_psd_blocked"
    turn = tool_context.invocation_id
    parts = getattr(tool_context.user_content, "parts", None) or []
    text = " ".join(p.text or "" for p in parts)
    requested = set(user_widths(text))
    width = args.get("bin_width_angstrom", 0.1)
    if (
        tool_context.state.get(key) == turn
        or width != 0.1
        or (requested and requested != {0.1})
    ):
        tool_context.state[key] = turn
        return dict(
            isError=True,
            structuredContent=dict(
                error="INVALID_ARGUMENT",
                blocked_before_mcp=True,
                reason="Zeo++ supports only 0.1 Å bins. Stop. Ask the user to approve a different width in a new turn. No distribution was computed.",
            ),
        )
    return None
