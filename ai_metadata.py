import argparse
import json
import os
import re
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

API_URL = "https://api.anthropic.com/v1/messages"

DEFAULT_MODEL = "claude-haiku-4-5-20251001"
DEFAULT_BATCH_SIZE = 5
DEFAULT_TOKENS_PER_FILE = 150
DEFAULT_PROMPT_CHARS = 250
DEFAULT_SLEEP = 0.5


# ---------- utils ----------

def clean(text):
    return " ".join(text.replace("\r", "").split())


def get_key():
    k = os.environ.get("CLAUDE_API_KEY", "").strip().strip("\"'")
    if not k:
        raise SystemExit("Set CLAUDE_API_KEY")
    return k


# ---------- frontmatter ----------

def parse_frontmatter(text):
    if text.startswith("---\n"):  # fix 1: was "---", now "---\n"
        end = text.find("\n---", 4)
        if end != -1:
            raw = text[4:end]
            body = text[end+5:].lstrip("\n")
            data = {}
            key = None
            for line in raw.splitlines():
                if not line.strip():
                    continue
                if line.lstrip().startswith("- "):
                    if key:
                        data.setdefault(key, []).append(line.strip()[2:])
                    continue
                if ":" in line:
                    k, v = line.split(":", 1)
                    k, v = k.strip(), v.strip().strip('"')
                    if v == "":
                        key = k
                        data[k] = []
                    else:
                        key = None
                        try:  # fix 2: json.loads crash on malformed inline lists
                            data[k] = json.loads(v) if v.startswith("[") else v
                        except json.JSONDecodeError:
                            data[k] = v
            return data, body
    return {}, text


def build_frontmatter(fm):
    lines = ["---"]
    if fm.get("title"):
        lines.append(f"title: {json.dumps(fm['title'])}")
    if fm.get("summary"):
        lines.append(f"summary: {json.dumps(fm['summary'])}")
    if fm.get("tags"):
        lines.append("tags:")
        for t in fm["tags"]:
            lines.append(f"  - {t}")
    if fm.get("topics"):
        lines.append("topics:")
        for t in fm["topics"]:
            lines.append(f"  - {t}")
    if fm.get("soul"):
        lines.append(f"soul: {json.dumps(fm['soul'], ensure_ascii=False)}")
    if fm.get("mind"):
        lines.append(f"mind: {json.dumps(fm['mind'], ensure_ascii=False)}")
    if fm.get("tonality"):
        lines.append(f"tonality: {json.dumps(fm['tonality'], ensure_ascii=False)}")
    if fm.get("atlas"):
        lines.append(f"atlas: {json.dumps(fm['atlas'], ensure_ascii=False)}")
    lines.append(f"metadata_generated_at: {datetime.utcnow().isoformat()}Z")
    lines.append(f"metadata_source: claude/{DEFAULT_MODEL}")
    lines.append("---\n")
    return "\n".join(lines)


def load_file(p):
    return parse_frontmatter(p.read_text(encoding="utf-8"))


def save_file(p, fm, body):
    p.write_text(build_frontmatter(fm) + body, encoding="utf-8")


# ---------- api ----------

def call(prompt, max_tokens):
    data = json.dumps({
        "model": DEFAULT_MODEL,
        "max_tokens": max_tokens,
        "temperature": 0,
        "messages": [{"role": "user", "content": prompt}]
    }).encode()

    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "x-api-key": get_key(),
            "anthropic-version": "2023-06-01"
        }
    )

    try:  # fix 3: was bare urlopen, now catches HTTP errors
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())["content"][0]["text"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"API {e.code}: {e.read().decode()}") from e


def parse_json(text):
    text = re.sub(r"^```.*?\n", "", text.strip())
    text = re.sub(r"\n```$", "", text)
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return json.loads(text)


# ---------- core ----------

def merge_tags(old, new):
    if isinstance(old, str):
        old = [old]
    seen = set()
    out = []
    for t in (old or []) + (new or []):
        t = re.sub(r"[^a-z0-9\-]", "-", str(t).lower()).strip("-")
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    return out


def process_batch(batch):
    n = len(batch)

    prompt = [
        f'Return ONLY a JSON array of {n} objects. '
        f'Each object must include these keys: '
        f'{{"summary":"1-2 sentences","tags":["x"],"topics":["x"],"soul":"...","mind":"...","tonality":"...","atlas":"..."}}.'
        f' Use the following rules for each note:\n'
        f'• SOUL: Describe the author\'s core identity, motivations, values, and decision patterns. '
        f'Use phrasing like "This aligns with your core value of ___" or "This contradicts your usual decision pattern of ___."\n'
        f'• MIND: Organize the note as a structured framework with core concept, mechanism, application, and edge cases. '
        f'Include a systems connection to chemistry, finance, automation, or learning when relevant.\n'
        f'• TONALITY: Match a direct, analytical, slightly informal but precise expression style. Keep it crisp and useful.\n'
        f'• ATLAS: Summarize the author\'s evolving interest profile and suggest the next logical step in their system. '
        f'Use phrasing like "Based on your past interest in ___, you may also want to consider ___".'
    ]

    for i, (p, fm, body) in enumerate(batch, 1):
        prompt.append(f"\nNOTE {i}: {fm.get('title') or p.stem}\n{clean(body)[:DEFAULT_PROMPT_CHARS]}")

    raw = call("\n".join(prompt), n * DEFAULT_TOKENS_PER_FILE)
    results = parse_json(raw)

    if not isinstance(results, list) or len(results) != n:  # fix 4: validate array length
        raise RuntimeError(f"Expected {n} results, got {results}")

    for (p, fm, body), meta in zip(batch, results):
        fm["title"] = fm.get("title") or p.stem
        fm["summary"] = meta.get("summary", "")
        fm["tags"] = merge_tags(fm.get("tags"), meta.get("tags"))
        fm["topics"] = meta.get("topics", [])
        fm["soul"] = meta.get("soul", "")
        fm["mind"] = meta.get("mind", "")
        fm["tonality"] = meta.get("tonality", "")
        fm["atlas"] = meta.get("atlas", "")
        save_file(p, fm, body)
        print("updated:", p.name)


# ---------- main ----------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dir")
    parser.add_argument("--max-files", type=int, default=0)
    args = parser.parse_args()

    files = sorted(Path(args.dir).glob("*.md"))

    to_process = []
    for p in files:
        fm, body = load_file(p)
        if fm.get("tags") and fm.get("soul") and fm.get("mind") and fm.get("tonality") and fm.get("atlas"):
            continue
        to_process.append((p, fm, body))
        if args.max_files and len(to_process) >= args.max_files:
            break

    batches = [to_process[i:i+DEFAULT_BATCH_SIZE] for i in range(0, len(to_process), DEFAULT_BATCH_SIZE)]

    for b in batches:
        process_batch(b)
        time.sleep(DEFAULT_SLEEP)


if __name__ == "__main__":
    main()
