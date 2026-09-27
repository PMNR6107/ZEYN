import glob
import re

total = 0
for f in sorted(glob.glob("tests/test_*.py")):
    content = open(f, encoding="utf-8").read()
    matches = re.findall(r"^def (test_\w+)", content, re.M)
    total += len(matches)
    print(f"{f}: {len(matches)} tests")
    for m in matches:
        print(f"  - {m}")
print(f"TOTAL TESTS: {total}")
