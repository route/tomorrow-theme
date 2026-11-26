# Tomorrow Light for JetBrains IDEs

A self-contained theme plugin: the light **Tomorrow** palette in the editor, the IDE's stock
light look everywhere else.

![Tomorrow Light in RubyMine](docs/preview.png)

## What it changes, and what it deliberately does not

`Tomorrow.theme.json` declares `"ui": {}` — no UI overrides at all. Tool windows, dialogs,
the main toolbar and the status bar render exactly as the bundled Light theme draws them, so
nothing in the chrome can drift out of sync when the IDE is upgraded. Only `editorScheme`
is ours.

The scheme pins no font. `EDITOR_FONT_NAME`, `EDITOR_FONT_SIZE`, `LINE_SPACING` and
`FONT_SCALE` are absent by design, so the global editor font settings win. The upstream
`.xml` files in `chriskempson/tomorrow-theme` do set them (`Monospaced` at 12pt, spacing
1.0) and silently shrink the editor font on import — that is removed here.

## Palette

| Role       | Hex       |
|------------|-----------|
| Background | `#FFFFFF` |
| Current line | `#EFEFEF` |
| Selection  | `#D6D6D6` |
| Foreground | `#4D4D4C` |
| Comment    | `#8E908C` |
| Red        | `#C82829` |
| Orange     | `#F5871F` |
| Yellow     | `#EAB700` |
| Green      | `#718C00` |
| Aqua       | `#3E999F` |
| Blue       | `#4271AE` |
| Purple     | `#8959A8` |
| Local variable | `#4BA3D1` |

## Install

```
./build.sh
```

Then in the IDE: **Settings → Plugins → ⚙ → Install Plugin from Disk…**, pick
`dist/tomorrow-light-1.6.0.zip`, restart, and select **Tomorrow** under
**Settings → Appearance & Behavior → Appearance → Theme**.

No marketplace account, no network access, no build tooling beyond `jar` and `zip`.

Upgrading from a build before 1.5.0: uninstall the old plugin first. It used the ID
`com.chriskempson.tomorrow.light`, so the IDE treats this one as a separate plugin. The theme selection carries over.

## Layout

```
src/META-INF/plugin.xml      plugin manifest, registers the theme provider
src/META-INF/pluginIcon.svg  plugin icon
src/Tomorrow.theme.json      theme descriptor (light, no UI overrides)
src/Tomorrow.xml             editor color scheme, parent_scheme="Default"
tools/preview.py             renders docs/preview.png from the scheme
build.sh                     packages src/ into dist/*.zip
```

`src/Tomorrow.xml` starts from the upstream `JetBrains/colors/Tomorrow.xml` and is brought
forward by `tools/modernize.py`. See [Modernization](#modernization).

## Modernization

The upstream scheme was written in 2013 and stops where the IDE of that era stopped.
`tools/modernize.py` fills the gaps from the palette above. It only ever adds keys the
scheme does not already define, so upstream colors stay authoritative, and it is safe to
re-run:

```
python3 tools/modernize.py src/Tomorrow.xml
```

**127 attribute keys added.** The largest group is the semantic `DEFAULT_*` set
(`DEFAULT_KEYWORD`, `DEFAULT_STRING`, `DEFAULT_INSTANCE_FIELD`, and so on). The upstream
scheme defines none of them, because `DefaultLanguageHighlighterColors` did not exist yet.
Every language plugin written since inherits from those keys rather than declaring its own,
which is why modern syntax rendered in the platform's blue-and-grey instead of Tomorrow.
The rest covers code spans in doc comments (`+code+` and `` `code` ``), inlay hints, breadcrumbs, inline debugger values, code vision, the block
terminal and its ANSI set, structured log output, rainbow highlighting, and diff states.

Tomorrow never defined a bright ANSI half, so those eight colors are derived by mixing each
accent 22% toward white; gutter stripes and diff bands use the same helper at 60%.

**57 global colors added, 5 replaced.** The replacements are deliberate departures from
upstream, listed here because they change colors the original did specify:

| Key | Upstream | Now | Why |
|-----|----------|-----|-----|
| `ADDED_LINES_COLOR` | `#4D4D4C` | `#C6D199` | Dark grey stripe in the VCS gutter, from before that gutter was colored |
| `MODIFIED_LINES_COLOR` | `#EFEFEF` | `#B3C6DF` | Near-invisible against the white background |
| `LINE_NUMBERS_COLOR` | `#4D4D4C` | `#8E908C` | Same weight as body text; every modern scheme mutes the gutter |
| `ANNOTATIONS_COLOR` | `#000000` | `#8E908C` | Pure black, off-palette, for VCS blame text |
| `SELECTED_TEARLINE_COLOR` | `#FFFFFF` | `#8E908C` | White on white |

**37 attributes replaced**, via `ATTRIBUTE_OVERRIDES`:

| Key | Upstream | Now | Why |
|-----|----------|-----|-----|
| `RUBY_SYMBOL` | `#718C00` | `#3E999F` | Same green as `RUBY_STRING`, so `:blabla` and `"blabla"` rendered identically. Aqua has the least competition in Ruby once operators and `%w` literals move off it. |
| `IDENTIFIER_UNDER_CARET_ATTRIBUTES` | `#E77673` on white text | `#D6D6D6`, no foreground | Salmon belonging to no part of the palette, louder than the `#EAB700` a real search uses, and the white foreground erased the syntax color of the highlighted symbol. |
| `WRITE_IDENTIFIER_UNDER_CARET_ATTRIBUTES` | `#E77673` on white text | `#D6D6D6`, no foreground | Same, for write access. Upstream sets both to the same value, so the two never did read apart. |
| `DIFF_INSERTED` | `BACKGROUND="0"` | `#C6D199` | See below |
| `DIFF_MODIFIED` | `BACKGROUND="0"` | `#B3C6DF` | See below |
| `DIFF_DELETED` | `BACKGROUND="0"` | `#D6D6D6` | See below |
| `DIFF_CONFLICT` | `BACKGROUND="0"` | `#EEBEBF` | See below |
| `TODO_DEFAULT_ATTRIBUTES` | `FOREGROUND="0"` | `#3E999F` | Same bare-integer bug: `TODO` comments rendered black instead of the italic comment grey around them. |
| `SEARCH_RESULT_ATTRIBUTES` | `FOREGROUND="0"` | no foreground | Same bug: matched text inside the yellow highlight turned black and lost its syntax color. |
| `TEXT_SEARCH_RESULT_ATTRIBUTES` | `FOREGROUND="0"` | no foreground | Same, for Find. |
| `WRITE_SEARCH_RESULT_ATTRIBUTES` | `FOREGROUND="0"` | no foreground | Same, for write usages. |
| `DEPRECATED_ATTRIBUTES` | `EFFECT_COLOR="0"` | `#4D4D4C` | Same bug: a pure black strikeout. The color can't be dropped, because a strikeout without one isn't drawn. |
| `RUBY_LINE_CONTINUATION` | `FOREGROUND="0"` | no foreground | Same bug: a trailing `\` rendered black. |
| `COFFEESCRIPT.EXPRESSIONS_SUBSTITUTION_MARK` | `FOREGROUND="0"` | no foreground | Same bug: `#{` and `}` rendered black. |
| `FOLDED_TEXT_ATTRIBUTES` | `#18191A`, underlined | `#8E908C` on `#EFEFEF` | The Tomorrow Night background, so folded regions and collapsed markdown link targets were solid black boxes. |
| `HAML_FILTER_CONTENT` | `#18191A` | `#EFEFEF` | Same, for HAML filter bodies. |

Ruby is further aligned with the author's Zed setup for Tomorrow:

| Key | Upstream | Now |
|-----|----------|-----|
| `RUBY_LOCAL_VAR_ID`, `DEFAULT_LOCAL_VARIABLE` | text color | `#4BA3D1`, so locals read apart from method calls |
| `RUBY_GVAR`, `RUBY_NTH_REF` | `#C82829` | `#4BA3D1`, not bold |
| `RUBY_CONSTANT` | `#EAB700` | `#4271AE`, matching constant declarations |
| `RUBY_OPERATION_SIGN`, `RUBY_HASH_ASSOC` | `#3E999F` / bold | text color, not bold |
| `RUBY_WORDS`, `RUBY_HEREDOC_ID`, `RUBY_HEREDOC_CONTENT` | aqua / yellow / text | `#718C00`, like every other string |
| `RUBY_KEYWORD`, `RUBY_METHOD_NAME`, `RUBY_SPECIFIC_CALL`, `RUBY_PARAMDEF_CALL`, `RUBY_IVAR`, `RUBY_CVAR`, `RUBY_STRING`, `RUBY_SYMBOL`, `RUBY_REGEXP`, `RUBY_ESCAPE_SEQUENCE` | bold | same color, regular weight |

The diff bands are an upstream bug rather than a taste call. The scheme writes colors as
bare integers with the leading zeros dropped — `ff00` for green, `ff` for blue — so `0` was
meant as "no color", but a modern IDE parses it as `#000000` and paints inserted and deleted
blocks solid black. Insert and modify reuse the VCS gutter stripe colors so the gutter and
the diff viewer agree; their error-stripe colors were `#00FF00` and `#0000FF` neon and are
now muted to match.

To keep the scheme strictly authentic, delete `COLOR_OVERRIDES` and `ATTRIBUTE_OVERRIDES`
from the script and re-run it against a fresh copy of the upstream file.

## Preview

`docs/preview.png` is rendered from the scheme itself, not captured from an IDE.
`tools/preview.py` tokenizes a sample Ruby file into the keys RubyMine's highlighter emits,
resolves each one through the same fallback chain the IDE uses, and screenshots the result
with headless Chrome in Monaco. Re-run it after changing colors:

```
python3 tools/preview.py src/Tomorrow.xml docs/preview.png
```

## Credit

Palette by [Chris Kempson](https://github.com/chriskempson/tomorrow-theme); the JetBrains
color scheme is Miles Johnson's contribution to that repository. Ported and maintained by
[Dmitry Vorotilin](https://github.com/route).
