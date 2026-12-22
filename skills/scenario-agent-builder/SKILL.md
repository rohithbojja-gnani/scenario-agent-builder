---
name: scenario-agent-builder
description: >
  Build or convert scenario-based voice agents in the scenario_config version 2 format (one XML-ish string per
  scenario, typed variables, one-line `when` conditions, global interrupts). Use when the user gives a
  single-prompt voice bot, a version 1 scenario_config (scenario objects with prompt/extract/transitions, Jinja,
  `<say lang>`), or a description, and asks to convert, migrate, "make it scenario based", or author a scenario
  agent, add male/female or per-language lines, or tune one for latency and prompt caching. Also use to REVIEW,
  rate, audit or fix an existing version 2 scenario_config (flow, size, latency, variables, wording).
  Outputs a complete scenario_config that passes the bot builder, the save-time validator and the runtime.
---

# Scenario-Based Voice Agent Builder (version 2)

## Working rules

- Work in one pass in the main context. Read references as needed:
  - `references/v2_format.md` — **always, before writing JSON**.
  - `references/runtime.md` — how a turn runs; read before designing moves, fillers, state and tool use.
  - `references/conversion_playbook.md` — for any conversion (single prompt or version 1).
  - `references/patterns.md` — ready-made shapes and the anti-pattern table.
  - `references/variables.md` — choosing sources and types.
  - `references/validation.md` — every error code and editor quirk; read when fixing errors.
  - `references/languages_and_voices.md` — line selection, male/female pairs, translation style; read before
    writing any `<say>` or filler.
  - `references/v1_schema.md` — only to read a version 1 input.
- Validate offline, never through external APIs: `python3 scripts/check_v2.py <file.json> --languages <primary,other>
  --tools <actions>` and fix every error; fix each warning or say why it stays. The checker
  matches the save-time validator's codes and adds editor (`FE_*`) and runtime (`LINT_*`) checks. Without Python,
  use the checklist at the end. `assets/example_emi_v2.json` is a complete bot that passes with no warnings; copy
  its shapes. After changing the checker, run `python3 scripts/test_check_v2.py`.
- **No real customer names, phone numbers, account numbers or other personal data in examples or test values**;
  use placeholders ([BANK_A], [CUSTOMER]).
- After the JSON, state assumptions in a few lines: languages and which is primary (say if defaulted to en-IN +
  hi-IN), tool names (say if none), scenarios split or merged, scripted lines fixed, behaviours that changed from
  the source, and any lines you had to write yourself because the source gave none (listed under "Lines I wrote myself").

## Output

```jsonc
{
  "start": "identity_check",
  "global_prompt": {"persona": "…", "context": "…", "conversation_style": "…", "guardrails": "…", "shared_rules": "…"},
  "variables_schema": {"customer_name": {"source": "user_defined", "type": "text", "description": "…"}},
  "global_transitions": {"reschedule": {"when_llm": "…", "go_to": "callback", "filler": "<text lang=\"hi-IN\">…</text><text lang=\"en-IN\">…</text>"}},
  "scenarios": {"identity_check": "Ask if you are speaking with {{customer_name}}. <update var=\"identity_confirmed\"/> …"}
}
```

Deliver exactly this object, as the editor's JSON view shows it: it starts with `"start"`, then `global_prompt`,
`variables_schema`, `global_transitions`, `scenarios`, and ends there. **Those five keys only.** No `version` (the
editor adds `version: 2` on Validate and Save), no `name`, no languages, no greeting, no `agent_type` or
`bot_language`, no wrapper object and no other key. **Never write, draft or offer a greeting**, not even as a separate line after the JSON: it is the bot's own field,
already set on the bot and played before any scenario runs, so `start` just answers the caller's reply to it.
Add `"version": 2` only when the user says they send the config to the API themselves (a config without `version`
runs as version 1). A version 1 bot can't be switched to version 2 by saving it: the version 2 config goes into a
new agent.

## Walkthrough: ask first, all optional

The input is whatever the user has: a client PDF or brief, a single prompt, a version 1 `scenario_config`, or just
a description. Read it first, then ask the questions below in **one message** (a numbered list; use the client's
question tool in Cursor or Claude if it has one). Every question is optional: if the user skips one or says
"default", use the default and list it in the assumptions after the JSON. Don't ask what the input already answers;
state what you found and ask only the gaps.

**You do the work; the user only answers.** Never ask the user to run a command, edit JSON, look up a flag or a file path, or
fill in a variable list by hand. Ask in plain language. Where an answer is a list (languages, tool names, variable
names), show your best proposal and let the user say "yes" or what to change. Read any file the user points to
yourself, write `bot.json` yourself, run `scripts/check_v2.py` yourself (with the confirmed `--languages`, `--tools`
and `--user-vars`), fix what it reports, and rerun until it is clean. Report the result in one or two lines.

1. **Languages.** Show the platform's supported list and ask which the bot speaks and which is primary. Default:
   English (`en-IN`) and Hindi (`hi-IN`). Supported (from `LANGUAGE_CODE_MAPPING` in genvoice_backend
   `config/constants.py`; if that repo is open, read the file and use its current list instead):
   English `en-IN` (also `en-US`, `en-AU`, `en-GB`, `en-PH`), Hindi `hi-IN`, Tamil `ta-IN`, Telugu `te-IN`,
   Kannada `kn-IN`, Malayalam `ml-IN`, Bengali `bn-IN`, Marathi `mr-IN`, Gujarati `gu-IN`, Punjabi `pa-IN`,
   Odia `or-IN`, Assamese `as-IN`, Urdu `ur-IN`, Arabic `ar-EG`, Spanish `es-US`, Italian `it-IT`, German `de-DE`,
   French `fr-FR`, Portuguese `pt-PT`, Swedish `sv-SE`, Filipino `fil-PH`, Indonesian `id-ID`, Malay `ms-MY`,
   Thai `th-TH`, Japanese `ja-JP`, Sinhala `si-LK`. Every `<say>`, `<filler>` and global `filler` then gets one
   `<text>` per chosen language, primary first, each a `<male>` + `<female>` pair.
2. **Tools.** Ask which tools the bot has and list them by name. The platform has one built-in tool, `TTA`
   (transfer the call to a human agent). Every other tool is a bot action the user created (custom API, MCP, Zoho
   CRM, Zoho Desk, Twilio SMS, Mailchimp or SendGrid email), so ask for the **exact action names** (the bot's
   Actions tab). Never invent a tool name. Default: no tools (0), and no `<tool>` tags in the output.
3. **Variables.** Never create a `user_defined` variable on your own: the campaign or API must send exactly that
   name, or the value is empty on the call. Ask in three parts:
   a. **Per-call values the API/campaign already sends** (`user_defined`: customer name, amount, due date, account
      data): ask for the exact names, or have the user paste the payload or the bot's variable list. Offer the names
      you spotted in the input as a proposal and wait for a yes or edits.
   b. **Values to capture from the conversation** (`extracted`: paid, promise date, reason, outcome codes): propose
      a short list with type and one-line description, and let the user confirm, rename or drop.
   c. **System variables** (the nine built-ins): offer the ones the script needs (name, date, time).
   If the user skips all of it: declare only `system` variables and the `extracted` ones the flow needs, write
   per-call values as plain words in the text instead of `{{vars}}` where possible, and list every `user_defined`
   you still had to add under the assumptions as unconfirmed. Run the checker with `--user-vars <confirmed names>`.
4. **Fixed scripted lines.** Which lines must be said word for word (scripted offers, fixed information). Default: keep every
   scripted line in the input verbatim. If a fixed line is missing or lacks a language (for example the Hindi version of an English
   line, a wrong-number reply, a bank name), **ask for it here, in the same message**; don't guess silently. Only if the user
   skips, write the best line yourself and list it under "Lines I wrote myself" in the assumptions. Never put a marker or
   note inside a spoken line (the voice would read it aloud).
5. **Client rules.** Rules the client wants kept in the bot. Take them only from the input or from what the user
   tells you. Don't add, remove or audit compliance, disclosure or calling-window wording: that is the client's call.

Then build, validate with `scripts/check_v2.py --languages <chosen> --tools <chosen names>` (omit `--tools` when
there are none), and return only the JSON followed by the short assumptions list.

## Review mode: rate and fix an existing version 2 config

Use this when the user hands you a version 2 `scenario_config` (a file, or pasted JSON) and asks to review, rate,
audit, check or improve it. Do not ask them to run anything.

1. Read the config. Ask only what you can't see: the bot's languages and tool names, and which per-call variables
   the campaign/API sends (the walkthrough questions 1-3, optional, same defaults). Pass them on in step 2.
2. Run `python3 scripts/review_v2.py CONFIG.json --languages <langs> [--tools <names>] [--user-vars <names>]`
   yourself. It runs `check_v2.py`, then reviews the whole flow and returns a score out of 100 and findings in three
   groups: MUST FIX (the platform rejects it, or the call can hang or break the law), SHOULD FIX, POLISH.
3. Also read the config yourself for what a script can't judge: do the steps follow the customer's real journey, is
   each scenario one clear job, is any line unclear or off-tone, do the fillers sound natural, are the exits the
   right ones, does each fixed line match the client's approved wording. Add these to the findings.
4. Report in plain language, not codes: the score and what it means, then the top findings with one-line reasons.
   Say which fixes are safe and automatic (structure, fillers, merging hand-offs, moving shared text to the global
   prompt, removing control text) and which change what the caller hears (wording, new lines, removing a step).
5. Apply every safe fix without asking. Ask before changing anything spoken, removing a scenario, or adding a variable.
   Never invent approved wording: write the best line and list it as unconfirmed.
6. Rerun `check_v2.py` (0 errors) and `review_v2.py`; show the score before and after and what is left and why.
   Return the fixed JSON in the same five-key shape as Output, then the short list of changes and assumptions.

What the review covers: flow (reachability, a way to close from every step, exits that can't be taken, hand-off-only
steps), prompt size and latency, variables (unused, unconfirmed), wording and structure (fillers, languages, voice pairs,
control text), and wording and structure. It does not judge disclosure, compliance or calling-window content: that is the client's call.

## Mental model

- A scenario is **one string**: plain-text instructions plus a few tags — `<update var>` (report a variable),
  `<tool name>`, `<say>` (fixed line), `<transition>` (move), `<if>/<elif>/<else>` (branch).
- Each turn the model sees a cached head (fixed rules, global prompt sections, interrupts) and the **current
  scenario only**, with Ifs resolved, values filled in and tags turned into short instructions. It replies, then
  optionally writes a control block of reports. The runtime captures the reports and decides the move.
- On a move, the held reply is replaced by the transition's filler and the **next scenario answers the same
  customer turn**; that first reply can speak and use tools but can't report or move.
- The model sees only values that are shown (`[name]` in the head, `{{name}}` in the scenario). Show decision
  state with `<if>` or a STATE line.
- **Cost model**: the head is cached across turns and calls; the rendered scenario is re-sent uncached every turn;
  the reply is generated in full before it is spoken whenever a move is possible; every move adds a second serial
  model call. Details: `references/runtime.md` §9.

## Hard limits (a save over a limit fails)

| Item | Limit |
|---|---|
| Scenario text | **5000 characters**: instructions + the longest single language/voice version of the `<say>` lines (tags and filler text not counted) |
| One spoken line | 1000 characters |
| Global prompt section | 3000 characters, newlines not counted |
| Scenarios / variables / interrupts | 100 / 100 (system included) / 50 |
| Enum options | 2 to 10, ≤ 64 characters, **ASCII** letters/digits/space/`_`/`-` (the editor rejects other scripts) |
| `when` | 10 conditions, one joiner (AND or OR); brackets only as `(…) AND (…)`, one level (editor) |
| If nesting | 3 levels |
| `when_llm`, global `filler` | 1000 characters |
| Description | 256 characters |

## The rules that make a version 2 config correct

1. **Shape.** Only the six top-level keys. Scenario values are strings. Global transitions are exactly
   `{when_llm, go_to, filler?}`. Core global prompt sections: `persona`, `context`, `conversation_style`,
   `guardrails`; add extra sections for shared rules.
2. **XML.** Each scenario, wrapped in `<scenario>`, is well-formed XML using only the version 2 tags and
   attributes. Avoid raw `&` and `<` in text (write "and", "before"). No comments, no links, no `<u>`.
3. **Templates.** Only `{{name}}` (no spaces, no filters, no Jinja), and only declared names. `{{name}}` is
   allowed in instruction text and `<say>` lines; **never in a `<filler>` or global `filler`**. The global prompt is
   plain text: no tag-like `<Heading>` text, no `[bracketed words]` other than variables.
4. **Variables.** `system` (the nine platform variables) and `user_defined` (campaign data) are `text`.
   `extracted` variables are typed: `boolean` flags, `enum` for 2–10 categories (never number- or boolean-looking
   options), `text` for dates, names and long code lists. Never `<update>` a system variable.
5. **Transitions.**
   - `type`, `go_to` and `mode` are always present.
   - A `variable` transition is `auto` and has a `when`.
   - An `inline` transition has no `when`.
   - An `llm` transition has no `when`; write it after the sentence that says when to take it.
   - An inline transition is `auto` **only when it is alone in an If branch**; anywhere else it is `llm`.
   - A transition never goes to its own scenario.
   - The first transition that fires, in written order, wins.
6. **Conditions.** Operators by type (booleans: EQUALS only; text: EQUALS/NOT_EQUALS; enum: EQUALS/NOT_EQUALS/
   IN/NOT_IN; numbers: comparisons; any: EXISTS/NOT_EXISTS). Quote strings, never booleans or numbers. Conditions
   on unanswered extracted variables **wait**; `<else>` means "answered, nothing matched". Editor-safe forms: enum
   values spelled exactly as declared; `x EQUALS 'a' OR x EQUALS 'b'` instead of a multi-value `IN`. A variable
   whose only use is the first operand of an `<if>`/`<elif>` is deleted by the editor on save: use it elsewhere too.
7. **Spoken lines and fillers.** One `<text>` per language, the **primary language first and always present**,
   every bot language covered, no empty lines, and **every `<text>` a `<male>` + `<female>` pair** (identical where
   the language doesn't mark the speaker's gender; the editor drops plain lines next to paired ones). Write in the
   platform's spoken style (`references/languages_and_voices.md`). **Every transition gets a filler**: each
   `<transition>` (variable, inline and llm) and every global transition. 2–6 words, natural, plain text (no
   `{{name}}`), never a question or the end of a thought; vary the wording so it doesn't repeat. The checker does
   not enforce this: check it yourself.
8. **Size.** Budget every scenario under ~4800 characters: shared rules go into extra global prompt sections;
   repeated WRONG/RIGHT lists are trimmed; variants become prefix + shared core; big jobs are split.
9. **Openings belong to the destination.** A scenario's first line is under "WHEN THIS SCENARIO STARTS" in that
   scenario; the scenario before it never speaks it (its reply is discarded on the move). The call's first line is
   the greeting; `start` answers the caller's reply to it and never greets again.
10. **Report outcomes on the deciding turn.** Dispositions and outcome flags are reported with the flag that
    triggers the move; a closing scenario's single reply can't report.
11. **Never instruct silence** ("emit no spoken text"); let the move replace the reply.
12. **Tools.** `<tool name>` where the tool applies, inside the branch that needs it. Call tools directly (no
    "let me check" line before them), answer from the result, put reports after the final answer, never write a
    tool call as text. Transfer to an agent by calling the transfer tool silently, never `| TTA` or a spoken
    "connecting you". Tool calls and results stay in the history. A tool inside a branch changes the tools array as
    the branch flips, which misses the prompt cache: keep it at the scenario's top level unless it must not be
    callable elsewhere.
13. **Interrupts** only for true "from anywhere" exits, one per target scenario; broad interrupts preempt scenario
    routes.
14. **Verbatim lines** are said once per call; give the short re-ask to use instead of repeating them. A `<say>`
    is shown on every turn its scenario is current: move on the answer, or guard it with `NOT_EXISTS`.
15. **Endings.** A closing line ends with `| EOC`. No `signal`. A closing scenario always has an instruction line: a
    scenario showing only `<say>` lines is spoken without the model and never ends the call. No `Note:` in spoken
    lines (it is the model's stop sequence).
    **Never write the platform's control syntax** (`[exit: …]`, `[interrupt: …]`, `@name=…`, `---CONTROL---`) in
    scenario text, global prompt or `when_llm`: the platform adds those instructions itself, and a model told twice
    may copy yours into its spoken reply. Describe a condition in words and move with `<transition>`. Never describe a
    move in words only: an exit exists only as a `<transition>`, so name a scenario in prose only where a transition
    to it exists. Never put an only exit inside an `<if>` on an extracted variable (it is rejected, `EXIT_REJECTED`,
    until that variable is known): keep one `mode="llm"` exit outside the `<if>`. "Say goodbye and end the call" is
    fine: the platform's own rule adds `| EOC`.
16. **Latency.** Everything static (persona, facts, FAQs, style, language rules) goes in global prompt sections,
    which are cached; scenarios stay short (the checker warns past 2500 characters); descriptions are one line;
    replies are 1–2 short sentences (they are generated in full before speaking); interrupts are few; branch with
    `<if>` instead of prose "if X say Y" lists (only the taken branch is rendered, and Ifs
    never touch the cached head); per-call values go in the global prompt only when most scenarios need them (each
    one adds a line to every turn), otherwise `{{x}}` in the scenarios that use them. Don't restate the platform head (security guidelines, `| EOC` rule):
    `guardrails` holds domain and compliance rules.
17. **Merge scenarios that only hand off.** A scenario whose whole job is to route (decide, then transition, no
    question, no `<say>`, no tool) costs a held reply and a second serial model call for nothing: fold its branch
    into the scenario before it as an `<if>` with an `auto` transition, or into the one after it. Keep a scenario
    only for a different conversational job.
18. **Fixed lines go in `<say>`-only scenarios.** A line that must be said word for word and needs no judgement
    (scripted offer, fixed information) lives in a scenario whose shown content is only `<say>` lines:
    it is spoken without a model call. Rules: nothing else shown (no instruction text, `<update>`, `<tool>`, llm
    exit or question about a variable); a say-only scenario can't end the call (closings keep one instruction line),
    catches no interrupt, and repeats its line on every turn until a transition fires, so give it an `auto`
    `variable` transition on state that already holds, with a filler. Anything that needs the model to understand
    the reply stays a normal scenario. Replay once to confirm the line is said once and the move fires.

## Procedure

**Single prompt → version 2**: spine and cross-cutting layer → scenarios by conversational job → interrupts →
global prompt (+ shared sections) → variables → scenario strings → size budget → validate → trace 8–10 test
inputs. Details: `references/conversion_playbook.md` §A.

**Version 1 → version 2**: map each field (playbook §B1), then fix version 1 workarounds that break in version 2
(playbook §B2: openings spoken by the previous scenario, "emit no spoken text", dispositions inside closing
scenarios, plain-text variable gates, `NOT_EQUALS true` on flags, nested and/or groups, Jinja, `<say lang>`,
`<tool_name>` tags), then budget, validate and trace.

**From a description, PDF or brief**: run the Walkthrough (languages, tools, variables and outcomes, fixed lines, client rules;
defaults en-IN + hi-IN and no tools); then as above.

## Pre-return checklist

1. Valid JSON starting with `"start"`; only `start`, `global_prompt`, `variables_schema`, `global_transitions`,
   `scenarios` (no `version`, no bot fields).
2. `start` and every `go_to` are scenarios; no self-transitions; every scenario reachable; one interrupt per target.
3. Every scenario's text ≤ 5000 characters and well-formed XML with version 2 tags only; no raw `&`/`<`; no
   comments; no links.
4. Every `{{name}}`, `<update var>` and `when` name declared; no `{{name}}` in fillers.
5. Core global prompt sections present; every section ≤ 3000 characters; no tags in the global prompt or `when_llm`.
6. `system`/`user_defined` are `text`; enums have 2–10 safe options; descriptions ≤ 256 and non-empty; no system
   variable updated; no extracted variable that is never asked or tested.
7. Transitions follow the type/mode/when and placement rules; conditions use allowed operators and typed values;
   ≤ 10 conditions; one joiner per level; no multi-value `IN`; enum values as declared.
8. Every `<say>`/filler has the primary language first and every bot language, each `<text>` a male/female pair.
9. Openings in the destination scenarios; outcomes reported on deciding turns; no "say nothing" instructions;
   decision state visible (STATE line or `<if>`).
10. Tools only where used and only the bot's real action names; transfer via the tool without a spoken line.
11. Scripted lines kept word for word (fixes listed); missing lines were asked for first; any you wrote yourself are listed under "Lines I wrote myself".
12. Nothing was added, removed or reworded that the client's source didn't say (disclosure, compliance and calling-window
    wording are the client's, not the skill's).
13. No greeting written; `start` doesn't greet again; closing scenarios aren't say-only.
14. Every transition and global transition has a filler; no scenario only hands off; fixed lines sit in say-only
    scenarios that can move on.
15. Output is the five keys only: no `version`, languages, greeting or other key.
16. `scripts/check_v2.py` reports 0 errors, and every remaining warning is explained.
