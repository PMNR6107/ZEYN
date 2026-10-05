import sys
sys.path.insert(0, ".")
from src.zeyn.intelligence.text_normalizer import TextNormalizer

test_cases = [
    "for tommoow make a schedule had a presetation about the project at 9 am",
    "send mail to manju.papasani@gmail.com from 2024cse.r270@svce.edu.in, regading tomoorow is holiday due heavy rain",
    "shedule calander: meet @ 9am & talk w/ rahul abt project presantation",
    "pls send emai to:rahul saying will be late ~15 mins bcz traffic",
    "cancle meting on monday w/ swami",
    "schedule presentation @10am + send info to team asap",
]

print("=== Text Normalization Test ===")
for case in test_cases:
    norm = TextNormalizer.normalize(case)
    print(f"Original:   {case}")
    print(f"Normalized: {norm}\n")
