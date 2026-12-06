# Learning SE vault: working rules

Obsidian vault for a beginner's software engineering roadmap. Roadmap: the roadmap note.
Phases: `Phase 1..4 Notes/`. Phases 3-4 use the "Pagebound" running story (see each phase's Start Here and Pagebound page).
Phase 3 lab code: `_tools/p3_labs/` (`starter/`, then `<note>_break/` for Lab 1 and `<note>/` for Lab 2, final state). Replay 35-53 in order: `python _tools/p3_labs/replay.py <run dir> [notes]` (needs pytest). Pictures: `python _tools/p3_svgs.py`.
AI track: `AI Engineering Notes/` (notes 69-82, Pagebound Season 3). Lab code lives in `_tools/ai_labs/` (starter + one folder per note); notes pull it in via `%% embed <file> %%` markers, so edit the file, then run `python _tools/embed_code.py "<note>"`. Replay labs: `python _tools/ai_labs/replay.py <run dir> [notes]` (needs scikit-learn; API labs need `_tools/ai_labs/.env`, git-ignored). Pictures: `python _tools/ai_svgs.py` (uses `_tools/svg_kit.py`).

## Writing style
- Simple English, teacher's voice, short sentences. Explain every new term the first time.
- Picture first: SVGs in `Phase N Notes/Images/` (embed with an exclamation mark plus a wikilink), plus Mermaid when simpler.
- Mermaid box labels must NOT start with `1. ` (renders "Unsupported markdown: list").
- Link with wikilinks. Every note has: frontmatter (title, tags, aliases), nav line (prev / Home / next / roadmap card), "After this note, you can" callout.

## Note recipe (Phases 3-4)
Incident Card -> Lab 1 Break It -> The Big Idea -> Lab 2 Fix It -> Practice (hidden answers in foldable callouts) -> "Can You Do This?" checklist -> Summary.
Target main-flow prose under ~1,000 words. Put long code in `> [!example]-` foldable callouts. If a note is too long, split a lab into its own note instead of trimming the story.

## Token-saving habits
- Do NOT read whole notes to edit them. Use `Grep` for the heading, then `Read` with offset/limit, then `Edit`.
- To check a lab: `python _tools/extract_code.py "<note>" [n]` lists / prints its code blocks.
- To check links: `python _tools/check_vault.py ["Phase 4 Notes"]` (files, headings, images). Run it after every batch edit. Headings other notes link to (e.g. in notes 37, 39, 45) must stay real headings.
- Pilot 1-2 notes and wait for the user's feedback before rolling a new style across a phase.
- Keep build scripts in `_tools/`, never only in the scratchpad (they get deleted).

## Testing rules
- Run code examples and use the real output in the notes. Replay labs in note order (earlier edits shift line numbers and timings).
- Git Bash rewrites a leading `/` in arguments; use paths without one.
- Render new SVGs (e.g. in Edge) and look at them; syntax checks are not enough.
- Say plainly what was not run (Terraform, Docker, cloud steps).

## Git
Commit after each finished batch so later diffs stay small. `.obsidian/workspace.json` is noise; don't commit it.
