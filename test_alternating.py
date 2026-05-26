import re
from itertools import product

def parse_alternating_elements(prompt):
    pattern = r'\(?\{([^}]+)\}\)?'
    matches = re.findall(pattern, prompt)
    return [match.split('|') for match in matches]

def replace_all_alternating_elements(prompt, replacements):
    def replace_match(match):
        nonlocal replacements
        replacement = replacements.pop(0)
        if match.group(0).startswith('('):
            return f"({replacement})"
        return replacement

    pattern = r'\(?\{([^}]+)\}\)?'
    return re.sub(pattern, replace_match, prompt)

def generate_all_permutations(prompt):
    alternating_elements = parse_alternating_elements(prompt)
    all_combinations = list(product(*alternating_elements))
    return [replace_all_alternating_elements(prompt, list(combination)) for combination in all_combinations]

# Test the new implementation
test_prompt = "((high quality)) professional photograph, ({cityscape|countryside}), (({black|white}) cat)"
permutations = generate_all_permutations(test_prompt)
for perm in permutations:
    print(perm)
