import re

# Sample from sid=6425 part 2
sample = '(generic_common-noun 0.000000 4 5 (\\"军士长\\"'
p1 = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', sample)
print(f"Test 1: {p1}")

# The Morris entry: generic_pu 0.000000 1 2 ("Morris"
sample2 = 'generic_pu 0.000000 1 2 ("Morris"'
p2 = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', sample2)
print(f"Test 2 (Morris): {p2}")
# This won't match because Morris uses (" not (\"

# More permissive pattern
p3 = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\?"([^"\\]+)', sample2)
print(f"Test 3 (permissive Morris): {p3}")

# Check 漫不经心
sample3 = '(generic_vv 0.000000 5 6 (\\"漫不经心\\"'
p4 = re.findall(r'(generic_[\w-]+) \S+ \d+ \d+ \(\\"([^\\]+)\\"', sample3)
print(f"Test 4 (漫不经心): {p4}")
