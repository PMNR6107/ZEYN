import json

transcript_path = r'C:\Users\manju\.gemini\antigravity-ide\brain\6ac8ef01-4b0d-4d41-bc24-01a486210cf7\.system_generated\logs\transcript_full.jsonl'
with open(transcript_path, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if '2192' in line or '294.6' in line or '294.69' in line:
            obj = json.loads(line)
            source = obj.get('source')
            msg_type = obj.get('type')
            content = str(obj.get('content', ''))
            thinking = str(obj.get('thinking', ''))
            full_text = content + ' ' + thinking
            for pattern in ['2192.24', '294.69', '2192', '294']:
                pos = full_text.find(pattern)
                if pos != -1:
                    print(f"Line {idx+1} [source={source}, type={msg_type}]: pattern={pattern}")
                    print(f"   Context: ...{full_text[max(0, pos-60):min(len(full_text), pos+60)]}...\n")
