import json

transcript_path = r"C:\Users\manju\.gemini\antigravity-ide\brain\6ac8ef01-4b0d-4d41-bc24-01a486210cf7\.system_generated\logs\transcript_full.jsonl"

with open(transcript_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        if idx >= 670 and idx <= 715:
            obj = json.loads(line)
            src = obj.get("source")
            typ = obj.get("type")
            content = str(obj.get("content", ""))
            thinking = str(obj.get("thinking", ""))
            txt = content if content else thinking
            print(f"Step {idx+1} [{src} / {typ}]:")
            lines = txt.splitlines()
            for l in lines[:10]:
                print(f"  {l[:120]}")
            if len(lines) > 10:
                print(f"  ... ({len(lines)-10} more lines)")
            print("-" * 60)
