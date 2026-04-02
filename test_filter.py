"""Quick test to verify the noise filter works correctly."""
import re

_NOISE_PATTERNS = [
    re.compile(r'^\s*$'),
    re.compile(r'^[^a-zA-Z]*$'),
    re.compile(r'#'),
    re.compile(r'=\s*\d'),
    re.compile(r'\b(int|float|str|print|input|def|import|return|class|for|while|if|else|elif|try|except)\s*[\(=]'),
    re.compile(r"^\s*[a-z_]+\s*[=,]\s*[a-z0-9_\"',\s]+$"),
    re.compile(r'https?://'),
    re.compile(r'^[A-Z][a-z]+(\s[A-Z][a-z]+){0,3}$'),
]
_MIN_LINE_WORDS = 6

def _is_noisy(line):
    s = line.strip()
    if not s:
        return True
    if len(s.split()) < _MIN_LINE_WORDS:
        return True
    for p in _NOISE_PATTERNS:
        if p.search(s):
            return True
    return False

test_lines = [
    ("Apna College",                                                  True),
    ("Type Conversion",                                               True),
    ("a, b = 1 , 2.0",                                               True),
    ("sum = a + b",                                                   True),
    ('a, b = 1 , "2"',                                               True),
    ("sum = a + b#error",                                             True),
    ("Type Casting",                                                  True),
    ("c = int(b)",                                                    True),
    ("int ( input ( ) ) #intInput in Python",                        True),
    ("Let's Practice Write a Program to input 2 numbers print sum.", True),
    ("A computer is an electronic device that processes data according to a set of instructions called a program.",  False),
    ("The CPU is the brain of the computer; it executes instructions and performs arithmetic and logical operations.", False),
    ("Newton's Second Law states that the net force equals mass times acceleration.", False),
    ("A stack is an abstract data type that follows the Last In First Out (LIFO) principle.", False),
]

print("=" * 65)
print("  Noise Filter Test Results")
print("=" * 65)
all_pass = True
for line, expected_filtered in test_lines:
    got_filtered = _is_noisy(line)
    status = "PASS" if got_filtered == expected_filtered else "FAIL"
    if status == "FAIL":
        all_pass = False
    tag = "FILTERED" if got_filtered else "KEPT    "
    print(f"  [{status}] [{tag}] {line[:65]}")

print("=" * 65)
print(f"  Overall: {'ALL PASS ✓' if all_pass else 'SOME FAILURES ✗'}")
print("=" * 65)
