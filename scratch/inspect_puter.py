import httpx
import re

resp = httpx.get("https://js.puter.com/v2/")
print("Length:", len(resp.text))

# Search for api calls
matches = re.findall(r'/drivers/[a-zA-Z0-9_\-/]+|/auth/[a-zA-Z0-9_\-/]+|/users/[a-zA-Z0-9_\-/]+', resp.text)
print("Unique endpoints:", sorted(list(set(matches))))

# Search for attempt_temp_user_creation
for line in resp.text.split("\n"):
    if "attempt_temp_user" in line or "create-temp-user" in line or "create_temp" in line:
        print("Found line:", line[:200])
