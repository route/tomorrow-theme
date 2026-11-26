#!/usr/bin/env python3
"""Add color keys introduced after the upstream scheme was written (2013).

Idempotent: keys already present in the scheme are never touched, so the
upstream Tomorrow colors stay authoritative. Only gaps are filled, using the
Tomorrow palette, and the attribute list is re-emitted in sorted order.
"""
import re
import sys
from pathlib import Path

BG, LINE, SEL = "ffffff", "efefef", "d6d6d6"
FG, COMMENT = "4d4d4c", "8e908c"
RED, ORANGE, YELLOW = "c82829", "f5871f", "eab700"
GREEN, AQUA, BLUE, PURPLE = "718c00", "3e999f", "4271ae", "8959a8"
LOCAL = "4ba3d1"

NORMAL, BOLD, ITALIC, BOLD_ITALIC = "0", "1", "2", "3"
BOXED, UNDERSCORE, WAVE, STRIKEOUT, BOLD_UNDERSCORE = "0", "1", "2", "3", "4"


def lighten(hex_color, amount=0.22):
    """Mix a color toward white; used for the bright half of the ANSI set,
    which Tomorrow itself never defined."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    mix = lambda c: round(c + (255 - c) * amount)
    return f"{mix(r):02x}{mix(g):02x}{mix(b):02x}"


def attrs(fg=None, bg=None, font=None, effect_color=None, effect=None):
    out = {}
    if fg is not None:
        out["FOREGROUND"] = fg
    if bg is not None:
        out["BACKGROUND"] = bg
    if font is not None:
        out["FONT_TYPE"] = font
    if effect_color is not None:
        out["EFFECT_COLOR"] = effect_color
    if effect is not None:
        out["EFFECT_TYPE"] = effect
    return out


ANSI = {
    "BLACK": FG, "RED": RED, "GREEN": GREEN, "YELLOW": YELLOW,
    "BLUE": BLUE, "MAGENTA": PURPLE, "CYAN": AQUA, "WHITE": SEL,
}

ADDITIONS = {}

# Semantic base keys (DefaultLanguageHighlighterColors). Every language plugin
# written since ~2015 inherits from these instead of declaring its own colors,
# so this block is what makes modern syntax pick up the Tomorrow palette.
ADDITIONS.update({
    "DEFAULT_KEYWORD": attrs(fg=PURPLE),
    "DEFAULT_STRING": attrs(fg=GREEN),
    "DEFAULT_NUMBER": attrs(fg=ORANGE),
    "DEFAULT_LINE_COMMENT": attrs(fg=COMMENT, font=ITALIC),
    "DEFAULT_BLOCK_COMMENT": attrs(fg=COMMENT, font=ITALIC),
    "DEFAULT_DOC_COMMENT": attrs(fg=COMMENT, font=ITALIC),
    "DEFAULT_DOC_COMMENT_TAG": attrs(fg=COMMENT, font=BOLD),
    "DEFAULT_DOC_COMMENT_TAG_VALUE": attrs(fg=BLUE),
    "DEFAULT_DOC_MARKUP": attrs(fg=AQUA),
    "DEFAULT_CONSTANT": attrs(fg=ORANGE),
    "DEFAULT_IDENTIFIER": attrs(fg=FG),
    "DEFAULT_LOCAL_VARIABLE": attrs(fg=LOCAL),
    "DEFAULT_PARAMETER": attrs(fg=ORANGE),
    "DEFAULT_INSTANCE_FIELD": attrs(fg=RED),
    "DEFAULT_STATIC_FIELD": attrs(fg=RED, font=ITALIC),
    "DEFAULT_INSTANCE_METHOD": attrs(fg=BLUE),
    "DEFAULT_STATIC_METHOD": attrs(fg=BLUE, font=ITALIC),
    "DEFAULT_FUNCTION_DECLARATION": attrs(fg=BLUE),
    "DEFAULT_CLASS_NAME": attrs(fg=YELLOW),
    "DEFAULT_CLASS_REFERENCE": attrs(fg=YELLOW),
    "DEFAULT_INTERFACE_NAME": attrs(fg=YELLOW),
    "DEFAULT_LABEL": attrs(fg=FG),
    "DEFAULT_METADATA": attrs(fg=YELLOW),
    "DEFAULT_ATTRIBUTE": attrs(fg=YELLOW),
    "DEFAULT_TAG": attrs(fg=RED),
    "DEFAULT_ENTITY": attrs(fg=AQUA),
    "DEFAULT_PREDEFINED_SYMBOL": attrs(fg=AQUA),
    "DEFAULT_VALID_STRING_ESCAPE": attrs(fg=AQUA),
    "DEFAULT_INVALID_STRING_ESCAPE": attrs(fg=RED, bg="ffe0e0"),
    "DEFAULT_COMMA": attrs(fg=FG),
    "DEFAULT_SEMICOLON": attrs(fg=FG),
    "DEFAULT_REASSIGNED_LOCAL_VARIABLE": attrs(effect_color=COMMENT, effect=UNDERSCORE),
    "DEFAULT_REASSIGNED_PARAMETER": attrs(effect_color=COMMENT, effect=UNDERSCORE),
    "DEFAULT_HIGHLIGHTED_REFERENCE": attrs(effect_color=BLUE, effect=UNDERSCORE),
    "DEFAULT_TEMPLATE_LANGUAGE_COLOR": attrs(bg="f6f6f6"),
})

# Inlay hints: parameter names, RBS/TypeScript inferred types, code vision.
# None of this existed in 2013; unstyled it renders in the platform's grey-blue.
ADDITIONS.update({
    "INLAY_DEFAULT": attrs(fg=COMMENT, bg=LINE),
    "INLAY_TEXT_WITHOUT_BACKGROUND": attrs(fg=COMMENT),
    "INLINE_PARAMETER_HINT": attrs(fg=COMMENT, bg=LINE),
    "INLINE_PARAMETER_HINT_CURRENT": attrs(fg=FG, bg=SEL),
    "INLINE_PARAMETER_HINT_HIGHLIGHTED": attrs(fg=FG, bg=SEL),
    "INLAY_BUTTON_DEFAULT": attrs(fg=COMMENT, bg=LINE),
    "INLAY_BUTTON_HOVERED": attrs(fg=FG, bg=SEL),
    "INLAY_BUTTON_FOCUSED": attrs(fg=FG, bg=SEL),
    "INLAY_BUTTON_HINT": attrs(fg=COMMENT),
    "CODE_VISION_DEFAULT": attrs(fg=COMMENT),
    "CODE_VISION_HOVERED": attrs(fg=BLUE, effect_color=BLUE, effect=UNDERSCORE),
    "CODE_LENS_BORDER_COLOR": attrs(fg=SEL),
    "INLINE_SUGGESTION": attrs(fg=COMMENT, font=ITALIC),
    "INLINE_STACK_FRAMES": attrs(fg=COMMENT, font=ITALIC),
})

# Breadcrumbs above the editor.
ADDITIONS.update({
    "BREADCRUMBS_DEFAULT": attrs(fg=COMMENT),
    "BREADCRUMBS_HOVERED": attrs(fg=FG, bg=LINE),
    "BREADCRUMBS_CURRENT": attrs(fg=FG, bg=SEL),
    "BREADCRUMBS_INACTIVE": attrs(fg=COMMENT),
})

# Inline debugger values shown at the end of the line while stepping.
ADDITIONS.update({
    "DEBUGGER_INLINED_VALUES": attrs(fg=COMMENT, font=ITALIC),
    "DEBUGGER_INLINED_VALUES_MODIFIED": attrs(fg=ORANGE, font=ITALIC),
    "DEBUGGER_INLINED_VALUES_EXECUTION_LINE": attrs(fg=GREEN, font=ITALIC),
    "DEBUGGER_SMART_STEP_INTO_TARGET": attrs(bg=SEL),
    "DEBUGGER_SMART_STEP_INTO_SELECTION": attrs(bg=YELLOW),
    "EVALUATED_EXPRESSION_ATTRIBUTES": attrs(bg=LINE),
    "EVALUATED_EXPRESSION_EXECUTION_LINE_ATTRIBUTES": attrs(bg=SEL),
    "NOT_TOP_FRAME_ATTRIBUTES": attrs(bg=LINE),
})

# Console: the bright half of the ANSI set plus the greys.
for name, color in ANSI.items():
    ADDITIONS[f"CONSOLE_{name}_BRIGHT_OUTPUT"] = attrs(fg=lighten(color))
ADDITIONS["CONSOLE_BLACK_OUTPUT"] = attrs(fg=FG)
ADDITIONS["CONSOLE_WHITE_OUTPUT"] = attrs(fg=SEL)
ADDITIONS["CONSOLE_DARKGRAY_OUTPUT"] = attrs(fg=COMMENT)

# The block terminal shipped in 2024 and carries its own ANSI keys.
for name, color in ANSI.items():
    ADDITIONS[f"BLOCK_TERMINAL_{name}"] = attrs(fg=color, bg=color, font=NORMAL)
    ADDITIONS[f"BLOCK_TERMINAL_{name}_BRIGHT"] = attrs(
        fg=lighten(color), bg=lighten(color), font=NORMAL
    )
ADDITIONS.update({
    "BLOCK_TERMINAL_COMMAND": attrs(fg=FG, font=BOLD),
    "BLOCK_TERMINAL_SEARCH_ENTRY": attrs(bg=YELLOW),
    "BLOCK_TERMINAL_CURRENT_SEARCH_ENTRY": attrs(bg=ORANGE),
    "BLOCK_TERMINAL_GENERATE_COMMAND_PROMPT_TEXT": attrs(fg=COMMENT, font=ITALIC),
    "TERMINAL_COMMAND_TO_RUN_USING_IDE": attrs(fg=BLUE, effect_color=BLUE, effect=UNDERSCORE),
    "TERMINAL_CLASS_NAME_LOG_REFERENCE": attrs(fg=BLUE, effect_color=BLUE, effect=UNDERSCORE),
})

# Structured log output in run/debug consoles.
ADDITIONS.update({
    "LOG_ERROR_OUTPUT": attrs(fg=RED),
    "LOG_WARNING_OUTPUT": attrs(fg=ORANGE),
    "LOG_INFO_OUTPUT": attrs(fg=FG),
    "LOG_DEBUG_OUTPUT": attrs(fg=COMMENT),
    "LOG_VERBOSE_OUTPUT": attrs(fg=COMMENT),
    "LOG_EXPIRED_ENTRY": attrs(fg=COMMENT, font=ITALIC),
})

# Editor affordances added over the years.
ADDITIONS.update({
    "CTRL_CLICKABLE": attrs(fg=BLUE, effect_color=BLUE, effect=UNDERSCORE),
    "INACTIVE_HYPERLINK_ATTRIBUTES": attrs(fg=COMMENT, effect_color=COMMENT, effect=UNDERSCORE),
    "BOOKMARKS_ATTRIBUTES": attrs(bg=LINE),
    "MARKED_FOR_REMOVAL_ATTRIBUTES": attrs(fg=RED, effect_color=RED, effect=STRIKEOUT),
    "LIVE_TEMPLATE_ATTRIBUTES": attrs(effect_color=BLUE, effect=BOXED),
    "LIVE_TEMPLATE_INACTIVE_SEGMENT": attrs(fg=COMMENT),
    "DELETED_TEXT_ATTRIBUTES": attrs(fg=COMMENT, effect_color=COMMENT, effect=STRIKEOUT),
    "INFORMATION_ATTRIBUTES": attrs(bg=LINE),
    "INFO_ATTRIBUTES": attrs(effect_color=COMMENT, effect=UNDERSCORE),
    "REGEXP_MATCHED_GROUPS": attrs(bg=LINE),
    "BLINKING_HIGHLIGHTS_ATTRIBUTES": attrs(bg=YELLOW),
    "JOIN_POINT": attrs(bg=LINE),
    "RUNTIME_ERROR": attrs(fg=RED, effect_color=RED, effect=WAVE),
    "ANNOTATION_ATTRIBUTE_NAME_ATTRIBUTES": attrs(fg=YELLOW),
    "STATIC_FINAL_FIELD_ATTRIBUTES": attrs(fg=ORANGE, font=ITALIC),
    "DOCUMENTATION_CODE": attrs(fg=FG, bg=LINE),
    "DOC_CODE_INLINE": attrs(fg=FG, bg=LINE),
    "DOC_CODE_BLOCK": attrs(fg=FG, bg=LINE),
})

# Rainbow highlighting (semantic per-identifier colors), added in 2017.
for i, color in enumerate((PURPLE, BLUE, AQUA, GREEN, ORANGE)):
    ADDITIONS[f"RAINBOW_COLOR{i}"] = attrs(fg=color)

# Diff states the 2013 scheme predates.
ADDITIONS.update({
    "DIFF_ABSENT": attrs(bg=LINE),
    "DIFF_UNKNOWN": attrs(bg=LINE),
    "DIFF_DELETED_FROM_FS": attrs(fg=COMMENT, effect_color=COMMENT, effect=STRIKEOUT),
    "FILESTATUS_ERRORS": attrs(fg=RED),
})

# Attribute keys are namespaced by plugin, so they may carry dots, slashes,
# spaces and dashes on top of the platform's SCREAMING_SNAKE_CASE.
def tint(hex_color, amount=0.6):
    """Mix a color toward white for gutter stripes and diff bands, which need
    to read as a wash behind text rather than as an accent."""
    return lighten(hex_color, amount)


# Attribute values changed on purpose, merged into whatever the upstream block
# already sets. Ruby symbols shipped in the same green as Ruby strings, which
# left `:blabla` and "blabla" indistinguishable; aqua is the accent with the
# least competition in Ruby (operators and %w literals).
ATTRIBUTE_OVERRIDES = {
    "RUBY_SYMBOL": {"FOREGROUND": AQUA, "FONT_TYPE": None},
    # Ruby follows the Zed Tomorrow setup: no bold anywhere, constants and class
    # names in blue alongside methods, local variables in a lighter sky blue so
    # they read apart from method calls, operators in the text color.
    "DEFAULT_LOCAL_VARIABLE": {"FOREGROUND": LOCAL},
    "RUBY_LOCAL_VAR_ID": {"FOREGROUND": LOCAL},
    "RUBY_GVAR": {"FOREGROUND": LOCAL, "FONT_TYPE": None},
    "RUBY_NTH_REF": {"FOREGROUND": LOCAL, "FONT_TYPE": None},
    "RUBY_CONSTANT": {"FOREGROUND": BLUE},
    "RUBY_KEYWORD": {"FONT_TYPE": None},
    "RUBY_METHOD_NAME": {"FONT_TYPE": None},
    "RUBY_SPECIFIC_CALL": {"FONT_TYPE": None},
    "RUBY_PARAMDEF_CALL": {"FONT_TYPE": None},
    "RUBY_IVAR": {"FONT_TYPE": None},
    "RUBY_CVAR": {"FONT_TYPE": None},
    "RUBY_STRING": {"FONT_TYPE": None},
    "RUBY_REGEXP": {"FONT_TYPE": None},
    "RUBY_ESCAPE_SEQUENCE": {"FONT_TYPE": None},
    "RUBY_HEREDOC_ID": {"FOREGROUND": GREEN, "FONT_TYPE": None, "EFFECT_TYPE": None},
    "RUBY_HEREDOC_CONTENT": {"FOREGROUND": GREEN, "FONT_TYPE": None},
    "RUBY_WORDS": {"FOREGROUND": GREEN, "FONT_TYPE": None},
    "RUBY_OPERATION_SIGN": {"FOREGROUND": FG},
    "RUBY_HASH_ASSOC": {"FOREGROUND": FG, "FONT_TYPE": None},
    # Clicking an identifier lit every occurrence in a salmon #E77673 that belongs
    # to no part of the palette, louder than the yellow a real search uses. The
    # white foreground on top of it also erased the syntax color of whatever was
    # highlighted. Drop to the grey the scheme already uses for selection and let
    # the text keep its own color.
    "IDENTIFIER_UNDER_CARET_ATTRIBUTES": {"FOREGROUND": None, "BACKGROUND": SEL},
    "WRITE_IDENTIFIER_UNDER_CARET_ATTRIBUTES": {"FOREGROUND": None, "BACKGROUND": SEL},
    # The diff viewer's four bands all carry BACKGROUND="0". The scheme writes
    # colors as bare integers without leading zeros elsewhere too ("ff00" for
    # green, "ff" for blue), so "0" was meant as "no color" but parses as
    # #000000, painting inserted and deleted blocks solid black. The insert and
    # modify bands reuse the gutter stripe colors so the two agree.
    "DIFF_INSERTED": {"BACKGROUND": tint(GREEN), "ERROR_STRIPE_COLOR": tint(GREEN, 0.4)},
    "DIFF_MODIFIED": {"BACKGROUND": tint(BLUE), "ERROR_STRIPE_COLOR": tint(BLUE, 0.4)},
    "DIFF_DELETED": {"BACKGROUND": SEL, "ERROR_STRIPE_COLOR": tint(COMMENT, 0.3)},
    "DIFF_CONFLICT": {"BACKGROUND": tint(RED, 0.7), "ERROR_STRIPE_COLOR": tint(RED, 0.4)},
    # Upstream painted these with the Tomorrow Night background #18191A, so
    # collapsed regions (markdown link targets, folded blocks) and HAML filter
    # bodies showed up as solid black boxes in the light scheme.
    "FOLDED_TEXT_ATTRIBUTES": {"FOREGROUND": COMMENT, "BACKGROUND": LINE, "EFFECT_TYPE": None},
    "HAML_FILTER_CONTENT": {"BACKGROUND": LINE},
    "TODO_DEFAULT_ATTRIBUTES": {"FOREGROUND": AQUA},
    "SEARCH_RESULT_ATTRIBUTES": {"FOREGROUND": None},
    "TEXT_SEARCH_RESULT_ATTRIBUTES": {"FOREGROUND": None},
    "WRITE_SEARCH_RESULT_ATTRIBUTES": {"FOREGROUND": None},
    "DEPRECATED_ATTRIBUTES": {"EFFECT_COLOR": FG},
    "RUBY_LINE_CONTINUATION": {"FOREGROUND": None},
    "COFFEESCRIPT.EXPRESSIONS_SUBSTITUTION_MARK": {"FOREGROUND": None},
}


# Values the upstream scheme sets to something that no longer works. Gutter
# stripes predate the VCS gutter being colored at all (added lines were grey
# on grey), and the line numbers were set to the full text color, which reads
# as heavy next to every modern scheme.
COLOR_OVERRIDES = {
    "ADDED_LINES_COLOR": tint(GREEN),
    "MODIFIED_LINES_COLOR": tint(BLUE),
    "LINE_NUMBERS_COLOR": COMMENT,
    "ANNOTATIONS_COLOR": COMMENT,
    "SELECTED_TEARLINE_COLOR": COMMENT,
}

COLOR_ADDITIONS = {
    "DELETED_LINES_COLOR": tint(RED),
    "WHITESPACES_MODIFIED_LINES_COLOR": tint(BLUE, 0.4),
    "IGNORED_ADDED_LINES_BORDER_COLOR": tint(GREEN, 0.4),
    "IGNORED_MODIFIED_LINES_BORDER_COLOR": tint(BLUE, 0.4),
    "IGNORED_DELETED_LINES_BORDER_COLOR": tint(RED, 0.4),
    "DIFF_SEPARATOR_WAVE": COMMENT,

    "VISUAL_INDENT_GUIDE": SEL,
    "STRING_CONTENT_INDENT_GUIDE": SEL,
    "SOFT_WRAP_SIGN_COLOR": COMMENT,
    "FOLDED_TEXT_BORDER_COLOR": SEL,
    "SELECTION_BACKGROUND_INACTIVE": LINE,
    "RECENT_LOCATIONS_SELECTION": LINE,
    "GRID_STRIPE_COLOR": LINE,
    "LOOKUP_COLOR": BG,
    "DOCUMENTATION_COLOR": BG,
    "DOC_COMMENT_GUIDE": SEL,
    "DOC_COMMENT_LINK": BLUE,
    "MODIFIED_TAB_ICON": BLUE,

    "INLINE_REFACTORING_SETTINGS_DEFAULT": LINE,
    "INLINE_REFACTORING_SETTINGS_HOVERED": SEL,
    "INLINE_REFACTORING_SETTINGS_FOCUSED": SEL,

    "FILESTATUS_ADDED": GREEN,
    "FILESTATUS_COPIED": GREEN,
    "FILESTATUS_MODIFIED": BLUE,
    "FILESTATUS_DELETED": COMMENT,
    "FILESTATUS_RENAMED": AQUA,
    "FILESTATUS_MERGED": PURPLE,
    "FILESTATUS_SWITCHED": PURPLE,
    "FILESTATUS_UNKNOWN": RED,
    "FILESTATUS_OBSOLETE": ORANGE,
    "FILESTATUS_SUPPRESSED": COMMENT,
    "FILESTATUS_HIJACKED": ORANGE,
    "FILESTATUS_NOT_CHANGED": FG,
    "FILESTATUS_NOT_CHANGED_IMMEDIATE": FG,
    "FILESTATUS_NOT_CHANGED_RECURSIVE": FG,
    "FILESTATUS_IDEA_FILESTATUS_IGNORED": COMMENT,
    "FILESTATUS_IDEA_FILESTATUS_DELETED_FROM_FILE_SYSTEM": COMMENT,
    "FILESTATUS_IDEA_FILESTATUS_MERGED_WITH_CONFLICTS": RED,
    "FILESTATUS_IDEA_FILESTATUS_MERGED_WITH_BOTH_CONFLICTS": RED,
    "FILESTATUS_IDEA_FILESTATUS_MERGED_WITH_PROPERTY_CONFLICTS": RED,

    "BLOCK_TERMINAL_BLOCK_BACKGROUND_START": BG,
    "BLOCK_TERMINAL_BLOCK_BACKGROUND_END": BG,
    "BLOCK_TERMINAL_HOVERED_BLOCK_BACKGROUND_START": LINE,
    "BLOCK_TERMINAL_HOVERED_BLOCK_BACKGROUND_END": LINE,
    "BLOCK_TERMINAL_SELECTED_BLOCK_BACKGROUND": LINE,
    "BLOCK_TERMINAL_SELECTED_BLOCK_STROKE_COLOR": SEL,
    "BLOCK_TERMINAL_INACTIVE_SELECTED_BLOCK_BACKGROUND": LINE,
    "BLOCK_TERMINAL_INACTIVE_SELECTED_BLOCK_STROKE_COLOR": SEL,
    "BLOCK_TERMINAL_ERROR_BLOCK_STROKE_COLOR": RED,
    "BLOCK_TERMINAL_PROMPT_SEPARATOR_COLOR": SEL,
    "BLOCK_TERMINAL_GENERATE_COMMAND_CARET_COLOR": FG,
    "BLOCK_TERMINAL_GENERATE_COMMAND_PLACEHOLDER_FOREGROUND": COMMENT,
}

for index, weight in enumerate((0.85, 0.75, 0.65, 0.55, 0.45), start=1):
    COLOR_ADDITIONS[f"VCS_ANNOTATIONS_COLOR_{index}"] = tint(BLUE, weight)


COLOR_RE = re.compile(r'[ \t]*<option name="([^"]+)"\s+value="([^"]*)"\s*/>[ \t]*\n')

BLOCK_RE = re.compile(
    r'[ \t]*<option name="([^"]+)">\s*\n(.*?)\n[ \t]*</option>[ \t]*\n',
    re.DOTALL,
)


def render(name, values):
    lines = [f'    <option name="{name}">', "      <value>"]
    for key, value in values.items():
        lines.append(f'        <option name="{key}" value="{value}" />')
    lines += ["      </value>", "    </option>"]
    return "\n".join(lines) + "\n"


def section(text, tag):
    start = text.index(f"<{tag}>") + len(tag) + 2
    return start, text.index(f"</{tag}>")


def rewrite_colors(text):
    start, end = section(text, "colors")
    body = text[start:end]

    entries = {m.group(1): m.group(2) for m in COLOR_RE.finditer(body)}
    leftover = COLOR_RE.sub("", body).strip()
    if leftover:
        sys.exit(f"unparsed content inside <colors>: {leftover[:200]!r}")

    replaced = {
        key: (entries[key], value)
        for key, value in COLOR_OVERRIDES.items()
        if key in entries and entries[key].lower() != value.lower()
    }
    added = {k: v for k, v in COLOR_ADDITIONS.items() if k not in entries}
    entries.update(COLOR_OVERRIDES)
    entries.update(added)

    rebuilt = "\n" + "".join(
        f'    <option name="{k}" value="{entries[k]}" />\n' for k in sorted(entries)
    ) + "  "
    return text[:start] + rebuilt + text[end:], replaced, added


def rewrite_attributes(text):
    start, end = section(text, "attributes")
    body = text[start:end]

    blocks = {m.group(1): m.group(0) for m in BLOCK_RE.finditer(body)}
    leftover = BLOCK_RE.sub("", body).strip()
    if leftover:
        sys.exit(f"unparsed content inside <attributes>: {leftover[:200]!r}")

    added = [key for key in ADDITIONS if key not in blocks]
    for key in added:
        blocks[key] = render(key, ADDITIONS[key])

    replaced = {}
    for key, changes in ATTRIBUTE_OVERRIDES.items():
        if key not in blocks:
            continue
        values = dict(re.findall(r'name="(\w+)" value="([^"]*)"', blocks[key]))
        before = {k: values.get(k) for k in changes}
        if before == changes:
            continue
        for field, value in changes.items():
            if value is None:
                values.pop(field, None)
            else:
                values[field] = value
        blocks[key] = render(key, values)
        replaced[key] = (before, changes)

    rebuilt = "\n" + "".join(blocks[k] for k in sorted(blocks)) + "  "
    return text[:start] + rebuilt + text[end:], added, replaced, len(blocks)


def main(path):
    text = Path(path).read_text()
    text, replaced, colors_added = rewrite_colors(text)
    text, attrs_added, attrs_replaced, attrs_total = rewrite_attributes(text)
    Path(path).write_text(text)

    for key, (before, after) in sorted(replaced.items()):
        print(f"colors     replaced  {key} {before} -> {after}")
    print(f"colors     added     {len(colors_added)}")
    for key, (before, after) in sorted(attrs_replaced.items()):
        for field, value in after.items():
            print(f"attributes replaced  {key} {field} {before[field]} -> {value or 'dropped'}")
    print(f"attributes added     {len(attrs_added)}")
    print(f"attributes total     {attrs_total}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "src/Tomorrow.xml")
