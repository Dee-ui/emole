"""try_samples.py: ask every sample question of the real models, and write the answers down for
the owner to approve (Step 4 group 3, open question Q-23).

    python scripts/try_samples.py                    (the chain your .env sets, as visitors get it)
    python scripts/try_samples.py --mode public      (the public demo's hosted chain)

The sample questions in web/static/samples.json are what testers click first, so each one is
asked through engine.ask(), exactly as on the website, and the answer is written to
docs/evidence/step4/samples_review.md: the sentence, the notes, the chart or not, the SQL,
the rows, the time and the model. Read it, and approve the list or say which to change.
About 10 to 20 model calls in all (greetings and refusals use none), well inside a day's
free quota. Keys are never printed.
"""
import argparse
import json
import sys
import time
from datetime import datetime

from emole import config

OUT = config.PROJECT_ROOT / "docs" / "evidence" / "step4" / "samples_review.md"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Ask every sample question of the real models.")
    parser.add_argument("--mode", choices=["local", "team", "public"], help="the provider chain to use")
    args = parser.parse_args(argv)
    if args.mode:
        config.EMOLE_MODE = args.mode
    from emole.pipeline import engine, llm
    samples_file = config.PROJECT_ROOT / "web" / "static" / "samples.json"
    samples = json.loads(samples_file.read_text(encoding="utf-8"))
    chain = ", ".join(link.name for link in llm.chain())
    lines = [f"# Sample questions, answered live ({datetime.now():%d %b %Y %H:%M})", "",
             f"Mode: `{config.EMOLE_MODE}`. Chain: {chain}. Each question went through `engine.ask()`, "
             "as on the website. Approve the list, or name the ones to change (Q-23).", ""]
    problems = 0
    for i, s in enumerate(samples, 1):
        print(f"[{i}/{len(samples)}] {s['text']}")
        started = time.time()
        out = engine.ask(s["text"], save_chart_files=False)
        took = round(time.time() - started, 1)
        rows = len(out["df"]) if out.get("df") is not None else 0
        ok = out.get("kind") in ("text", "chart", "chat")
        problems += 0 if ok else 1
        landing = " (on the landing page)" if s.get("landing") else ""
        flag = "" if ok else "  <- CHECK THIS ONE"
        said = (out.get("sentence") or out.get("text") or "").splitlines()
        lines += [f"## {i}. {s['text']}", "",
                  f"- **Group / kind:** {s['group']} / {s['kind']}{landing}",
                  f"- **Answer type:** {out.get('kind')}{flag}; **rows:** {rows}; **time:** {took} s; "
                  f"**model:** {out.get('provider') or 'none (code)'}",
                  "", "**What she said:**", "", *[f"> {line}" if line.strip() else ">" for line in said], ""]
        for note in out.get("notes") or []:
            lines.append(f"- Note: {note}")
        if out.get("sql") and out["sql"] != "NO_SQL":
            lines += ["", "<details><summary>SQL</summary>", "", "```sql", out["sql"], "```", "",
                      "</details>"]
        lines.append("")
        time.sleep(1)                                     # gentle on the free per-minute limits
    answered = len(samples) - problems
    lines += ["---", "", f"{answered} of {len(samples)} answered as text, chart or a fixed reply."]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {OUT}: {answered} of {len(samples)} answered.")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
