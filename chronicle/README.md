# Chronicle development guide

Each language has one source under [locales](locales). The standalone game, desktop app and LAN page all run the same embedded script. No locale fetch or build step is required to play.

## Editing and building

1. Edit a single locale JSON file. Its `scenes` map holds conversations, `brutal.*` passages and `story.*` narration. The former DIALOGUE, BRUTAL_STORIES, EPIC and inline passages all use this map. The language's `grammar`, editor `titles`, shared scene `aliases` and selection `motifs` live beside it.
2. For a new variant, copy a row in the same scene, assign an unused permanent ID such as `en.story.march.second-watch` and edit its text and weight. Preserve IDs across translation edits and reordering. The migrated suffixes were assigned once. Never recalculate them or reuse deleted IDs. Row order still affects seeded draws.
3. For a new scene, add its key, category, trigger and allowed slots to [definitions.json](definitions.json). For speech add a two-piece preview cast, roles, sample squares and relevant skill tags. Add titles and rows in each locale or explicitly alias a compatible scene. Add the condition and placement in [director.js](director.js) or [conversations.js](conversations.js). The metadata describes the trigger. The ordered functions enforce eligibility and precedence. Add an example and a competing case to the tests.
4. From the repository root run the following commands with Node 22 or later.

```sh
node chronicle/build.cjs
node chronicle/build.cjs --check
node dialogue.test.cjs
node chronicle.test.cjs
python menu_test.py
python archive_test.py
python lan_test.py
```

Commit source changes alongside `fortune-chess.html` and `dialogue-defaults.json`. Only the marked Chronicle sections in the HTML are generated. The defaults JSON is a generated v2 pack with an additional slot manifest for the server. The builder checks translations, aliases, IDs, placeholders and row shape. CI also rejects stale bundles. See [DEVELOPMENT.md](../DEVELOPMENT.md) for desktop dependencies and the complete suite.

[baseline.cjs](baseline.cjs) replays eight games against [v1.7.2 fingerprints](baseline.json) covering game state, RNG state and the exact ordered Chronicle entries in 13 languages. [content-baseline.json](content-baseline.json) additionally pins all migrated rows and weights, including rare scenes. For intentional editorial changes, review the text diff and rerun the fixtures. Update only affected fingerprints after verifying the differences. Each content digest is SHA-256 of UTF-8 `JSON.stringify(locale.scenes)`. Gameplay fingerprints should stay unchanged for text edits.

## From action to rendered entries

- [events.js](events.js) defines the version 5 event vocabulary and snapshots participants when the engine emits an event. A participant carries persistent `id`, current `type`, `color`, `skill` and `home`. Squares are board indexes 0 through 63, starting at a8. Frame `end` is the exclusive event offset. Read events in order from the previous offset. A single action can contain multiple attempts, rolls and consequences.
- [context.js](context.js) resolves actor, intended target, destination, actual victim square, threats and witnesses against the boards immediately before and after that frame. It can restore the original attack after an interruption. Character history follows IDs through changes of side, promotion and revival. A projected mate is a dramatic cue only.
- [director.js](director.js) emits the action header, attempted order, protection effects, ordered outcomes and aftermath. Castling precedes finishing blows, then captures, checks, danger and quiet moves. Chess960 uses explicit king and rook notation. [conversations.js](conversations.js) reserves at most one exchange per action, including a resumed attack. Former comrades take priority over skill-based capture exchanges. Witnesses are ranked on the resulting board. Dialogue tags and optional closing words preserve speaker order.
- [selector.js](selector.js) maintains separate seeded streams per motif within one reconstruction. Equal positive weights avoid immediate repeats when possible. Unequal weights use proportional draws with replacement. A muted scene stays muted. The original execution/plea choice has its own stream. The selector never calls engine randomness.
- [formatter.js](formatter.js) handles piece names, inflection, substitutions, dice and technical messages. [index.js](index.js) walks the requested prefix with its own selector and allegiance history. [renderer.js](renderer.js) receives prepared entries, uses text nodes, sets RTL for Arabic and Persian and skips identical repaints. Changing the history, frame, event tail, count, language, edition or seed invalidates the cached view. Treat recorded frames, events and editions as immutable. Replace the history for in-place corrections.
- [schema.js](schema.js) validates packs, upgrades old exchanges and records edition boundaries. [editor.js](editor.js) handles previews, variants, import, export and saving. Workshop controls use English or Chinese. Scene titles and text use the selected content language.

| Events | Interpretation |
| --- | --- |
| `attempt`, `move`, `castle`, `enPassant`, `capture` | Orders include the actor, from/to and optional target and victim square. Only completion events establish movement or capture. Castling carries rook squares. |
| `skill`, `roll`, `refusal`, `flight` | Activations and individual dice carry skill and square. A roll records source, die, hit and any forced result. Fear and Terror can prevent movement or remove the actor. |
| `offer`, `blocked`, `defect` | Negotiator count and extra attempts, prevention cause and guard, or the original participants and new color. |
| `swift`, `pass`, `resume`, `cancel` | Pending action, declined response or resolution of the original attack. The pending descriptor carries origin, destination and both IDs. |
| `promotion`, `revival`, `occupied` | New type and skill, or the Prophet's return square and outcome. |
| `bot`, `fallback`, `timeout`, `end` | Move source, fallback, timed seat or result with winner and reason. Agreement and resignation use the existing result UI. |
| `legacy` | Archived technical text only. No new rule or scene consumes it. |

## Pack format and substitutions

A v2 pack may contain all languages or just overrides. Each supplied scene replaces its entire list. Use a row per variant in a spreadsheet, keyed by locale, scene and ID. The following example contains one passage and one conversation.

```json
{
  "format": "fortune-narrative",
  "version": 2,
  "scenes": {
    "en": {
      "story.march": [
        {"id":"custom.scout","weight":2,"narration":"{actor} advances from {from} to {to}."}
      ],
      "royal": [
        {"id":"custom.challenge","weight":1,"first":"Who goes there?","second":"A friend.","narration":"","closing":""}
      ]
    }
  }
}
```

Use 1–100 rows per scene and integer weights 0–100. A zero disables one row. Each ID must be unique across the collection, with 1–120 ASCII letters, digits, dots, underscores or hyphens. Each field allows up to 600 characters. Speech requires both lines. Set the stage narration to an empty string to omit it. Closing dialogue is optional. Standalone narration must contain text. Packs are limited to 4 MB.

Only the placeholders listed in the scene's `slots` are accepted. Double braces print literal braces. Expressions, property lookups and HTML are never executed.

| Placeholders | Meaning and context |
| --- | --- |
| `first`, `second`, `peril` | Speaker names and the ordinary or imminent-mate danger adjective for conversations. |
| `from`, `to`, `spot` | Origin, intended destination and victim square. The latter differs for en passant. |
| `actor`, `target`, `actorNoun`, `targetNoun` | Colored piece names and contextual noun forms for orders, combat and consequences. |
| `king`, `kingSquare`, `details` | Threatened king, square and localized participant summary in threat scenes. |
| `verb`, `rook`, `rookFrom`, `rookTo` | Movement verb by type, or rook name and squares during castling. |
| `ally`, `allySquare`, `guard` | Inspiring ally and square, or protecting square during blocked negotiations. |
| `count`, `voices`, `terms`, `reason` | Negotiator count, singular/plural noun, technical offer summary and prevention explanation. |
| `team`, `turn`, `swift`, `skip`, `fallback` | Acting or recruiting side and translated turn, interruption, pass and backup labels. |
| `brave`, `inspire`, `eloquent`, `brutal` | Translated skill labels in the corresponding skill and negotiation scenes. |
| `piece`, `gift`, `home` | Promotion type and skill, or the Prophet's home square. |
| `victor`, `landing` | Capturing piece and optional en passant landing annotation. |
| `winner`, `verdict` | Winning side and technical game result in ending scenes. |

Grammar templates additionally use `actor` for a turncoat title, `skill` for a die label and `brutal` and `yes` for a forced result. The locale chooses name order, role and dialogue separators, punctuation, verb forms, capitalization and noun rules. Keep full sentence templates where word order matters. Article and gender handling in `inflect` covers the current translations.

## Saves and fallback

Games store the action journal, frames, story seed and sparse custom editions indexed by the first affected frame. Review and resume reconstruct with those editions. Changing defaults can change uncustomized passages in old replays. No full rendered Chronicle is saved. LAN protocol 2 requires updated peers and keeps personal collections off the wire.

The existing local storage key and hosted dialogue file still accept `fortune-dialogue` v1. Migration generates stable IDs from the old fields, disambiguates duplicates and escapes literal braces. Saving from Workshop writes v2. Version 4 string logs retain technical messages in the archive. There is no separate historical literary renderer. Older command-only games retain the existing best-effort replay and review fallback.

An invalid import leaves the draft intact. An unreadable installed pack uses defaults and requires confirmation before replacement. A malformed saved book is retained for export and falls back for its interval. A missing passage tries the locale alias, local defaults and English, then skips the scene. If reconstruction fails the view falls back to technical events. The engine can continue without narration.

## Spreadsheet editorial workflow

Use the Updates tab of the editorial workbook. One pending row per language and variant; leave language tabs alone until changes merge. Download Updates as CSV (UTF-8). Do not commit editorial exports or credentials.

| Action | Required fields |
| --- | --- |
| ADD | Language, Scene key, complete dialogue or narration; title if first localized scene. ID optional; default weight 1. |
| REPLACE | Language, Scene key, Variant ID; only fields to change. Blank means unchanged, `[CLEAR]` removes optional stage narration or closing speech. |
| DELETE | Language, Scene key, Variant ID. Last variant cannot be deleted; set weight 0 instead. Deleted IDs are retired. |
| NEW_SCENE | Language, proposed Scene key, Trigger condition, localized title and complete dialogue/narration. Agent implements the definition and trigger first. Further variants use ADD. |

```sh
node chronicle/editorial.cjs diff updates.csv
node chronicle/editorial.cjs import updates.csv --apply
node chronicle/editorial.cjs validate
node chronicle/editorial.cjs preview en defiance
node chronicle/editorial.test.cjs
node dialogue.test.cjs
node chronicle.test.cjs
node chronicle/editorial.cjs export /tmp/narrative-catalogue
```

The importer validates the entire pending batch before writing; it updates only affected locale sources, rebuilds both generated outputs, and reports before/after rows plus generated IDs. Dry run is the default. Keep the working tree clean before applying. Review the diff, update only intentionally affected content/replay fingerprints, and run full checks before merging. The importer never rewrites golden hashes automatically. After merge, refresh affected catalogue tabs by stable ID, preserve existing human trigger descriptions unless explicitly revised, record generated IDs in Updates, and mark Applied with released version. Never mark pending rows applied merely because a dry run succeeded.

For a new trigger add a definition with `optional: true`, a human-readable `description`, valid slots and (for dialogue) preview cast/roles/squares. Implement trigger and precedence in director/conversations. Only add content in requested locales. Missing optional content never falls back to English. A failed optional exchange returns false without consuming the conversation slot; use `if (voice.exchange(...)) return;` or equivalent, and continue the existing localized branch when false. Standalone `tell` returns whether it emitted a row, so use existing localized scene on false. Existing required scenes, aliases and muted-scene behavior remain unchanged. Test positive, negative, competing and missing-locale cases for every new trigger. The importer cannot infer executable conditions from prose.
