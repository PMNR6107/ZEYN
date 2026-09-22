import httpx
import re

text = httpx.get("https://js.puter.com/v2/").text
matches = re.findall(r'puter\.[a-zA-Z0-9_.]+', text)
print("Puter string constants:", set([m for m in matches if len(m) < 40]))
