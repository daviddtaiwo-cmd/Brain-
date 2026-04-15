# Second Brain Pipeline Manual

## Overview
This manual explains how your Claude → Obsidian Second Brain pipeline works. It is written for a 13-year-old and shows the exact steps to:

- convert Claude conversation exports into markdown notes
- add AI metadata (summary, tags, topics)
- infer related notes and note links
- import files into your Obsidian vault safely

This pipeline uses Python scripts and a local Obsidian vault called `Brain`.

## Files in the pipeline

These are the main scripts you have now:

- `parser.py` — reads Claude JSON and makes markdown notes.
- `ai_metadata.py` — adds AI metadata to each note.
- `auto_import.py` — finds Claude JSON files and imports them into Obsidian.
- `note_graph.py` — finds related notes using tags/topics/titles.
- `link_extractor.py` — finds `[[wikilinks]]` inside notes and writes explicit link data.
- `ai_metadata_download.py` — a clean copy of the metadata script for sharing.

You also have an Obsidian vault at:

- `/Users/davidtaiwo/Library/Mobile Documents/com~apple~CloudDocs/Brain`

And a Claude export folder at:

- `/Users/davidtaiwo/Downloads/Claude CONVOS`

## What each script does

### `parser.py`
This script reads `conversations.json` or a Claude export and turns each conversation into a markdown file.

What it creates in each note:
- a frontmatter block with title, date, summary, and tags
- a note title heading
- the full conversation text with `User:` and `Claude:` labels

Why it matters: this is the first step that converts raw JSON into notes you can read.

### `ai_metadata.py`
This script reads your notes and uses Claude to add better metadata.

What it adds:
- `summary` — a short human-readable summary of the note
- `tags` — useful topic tags like `chemistry`, `web-game`, or `electrochemistry`
- `topics` — short keywords for search and organization

Why it matters: these tags let Obsidian organize your notes better and let you filter or group them.

### `auto_import.py`
This script automatically finds Claude JSON files and imports them into your Obsidian vault.

What it does:
- looks for `conversations.json`
- converts it to markdown with `parser.py`
- writes the markdown into `Brain/AI_Processed` or your chosen folder
- can move processed JSON files into a safe `processed` folder later

Why it matters: this makes the import step automatic and safe.

### `note_graph.py`
This script looks at your notes and figures out which ones are related.

It uses:
- shared tags
- shared topics
- title word overlap

It writes `related_notes` into each note’s frontmatter.

Why it matters: this builds a knowledge graph even when the notes do not contain manual wiki links.

### `link_extractor.py`
This script scans note bodies for `[[wiki links]]`.

If it finds them, it writes:
- `wikilinks`
- `backlinks`

Why it matters: this builds explicit graph connections if you ever use wiki-style note linking.

## How to use the pipeline step by step

### Step 1: Open Terminal

On your Mac, open the Terminal app.

### Step 2: Go to your Brain folder

Type:

```bash
cd "/Users/davidtaiwo/Library/Mobile Documents/com~apple~CloudDocs/Brain"
```

Press Enter.

### Step 3: Test the parser

This checks that the first step works.

```bash
python3 parser.py "/Users/davidtaiwo/Downloads/Claude CONVOS/conversations.json" --out "./output"
```

If it works, it will write markdown files into `output`.

### Step 4: Check the output

Look at the files:

```bash
ls -1 ./output | head
```

Then open one note:

```bash
cat ./output/conversation-1.md | sed -n '1,25p'
```

### Step 5: Prepare Claude API access

If you want AI metadata, you need a Claude API key.

In Terminal:

```bash
export CLAUDE_API_KEY="sk-ant-<your_real_key>"
```

Then test that it is set:

```bash
echo "$CLAUDE_API_KEY"
```

If the key prints, you are ready.

### Step 6: Run the AI metadata stage

```bash
python3 ai_metadata.py "/Users/davidtaiwo/Downloads/Claude CONVOS/output" --max-files 1
```

That will add metadata to the first note.

If it works, remove `--max-files 1` to process all files:

```bash
python3 ai_metadata.py "/Users/davidtaiwo/Downloads/Claude CONVOS/output"
```

### Step 7: Run note graph inference

This finds related notes using tag/topic/title similarity.

```bash
python3 note_graph.py "/Users/davidtaiwo/Downloads/Claude CONVOS/output" --top 5 --min-score 2
```

### Step 8: Run wiki link extraction if you use `[[links]]`

```bash
python3 link_extractor.py "/Users/davidtaiwo/Downloads/Claude CONVOS/output" --dry-run
```

If it looks good:

```bash
python3 link_extractor.py "/Users/davidtaiwo/Downloads/Claude CONVOS/output"
```

### Step 9: Auto import JSON directly into vault

When you want to import raw export files directly into Obsidian:

```bash
python3 auto_import.py "/Users/davidtaiwo/Downloads/Claude CONVOS" --vault "/Users/davidtaiwo/Library/Mobile Documents/com~apple~CloudDocs/Brain" --output "AI_Processed"
```

This writes markdown directly into your vault in `AI_Processed`.

### Step 10: Always use dry-run first

Whenever you are not sure, use `--dry-run` first.

Example:

```bash
python3 auto_import.py "/Users/davidtaiwo/Downloads/Claude CONVOS" --vault "/Users/davidtaiwo/Library/Mobile Documents/com~apple~CloudDocs/Brain" --output "AI_Processed_test" --dry-run
```

This shows what would happen without changing files.

## What to do if something breaks

### If the parser fails
- check that `conversations.json` exists
- run `python3 -m py_compile parser.py`
- if it reports errors, do not run the full pipeline until they are fixed

### If the Claude API key is invalid
- get a new key from `https://console.claude.ai`
- use only one `sk-ant-` prefix
- keep the quotes around the key

### If file names are wrong
- make sure the paths are exact
- use quotes around paths that contain spaces

## What each command means

- `python3 parser.py ...` — convert JSON to markdown
- `python3 ai_metadata.py ...` — add AI-generated summary + tags
- `python3 note_graph.py ...` — infer related notes
- `python3 link_extractor.py ...` — export wiki-style link data
- `python3 auto_import.py ...` — import Claude JSON into Obsidian vault

## Safety rules

1. Never use `export CLAUDE_API_KEY` with a wrong key in public.
2. Never paste secrets into chat.
3. Always use `--dry-run` before writing real files.
4. Keep all scripts separate so you can test one stage at a time.

## How to add a new Claude export

1. Move the export folder into `Downloads`.
2. Run `auto_import.py` in dry-run.
3. When dry-run looks okay, run `auto_import.py` for real.
4. If you want AI metadata, run `ai_metadata.py` afterward.

## Example workflow

1. `python3 auto_import.py "~/Downloads/Claude CONVOS" --vault "~/Library/Mobile Documents/com~apple~CloudDocs/Brain" --output "AI_Processed" --dry-run`
2. `python3 auto_import.py "~/Downloads/Claude CONVOS" --vault "~/Library/Mobile Documents/com~apple~CloudDocs/Brain" --output "AI_Processed"`
3. `python3 ai_metadata.py "~/Downloads/Claude CONVOS/AI_Processed"`
4. `python3 note_graph.py "~/Downloads/Claude CONVOS/AI_Processed"`

## Notes for parents or teachers

This pipeline is built to let Claude exports become a knowledge vault. It is not a one-click magic button. It is a set of small scripts that each do one job.

The most important rule: do not run the write step until you have verified the dry-run first.

---

## Quick checklist

- [x] `parser.py` converts Claude JSON to markdown
- [x] `ai_metadata.py` adds metadata with Claude
- [x] `auto_import.py` imports JSON into Obsidian
- [x] `note_graph.py` infers related notes
- [x] `link_extractor.py` reads wiki links
- [x] `--dry-run` is available for safety
