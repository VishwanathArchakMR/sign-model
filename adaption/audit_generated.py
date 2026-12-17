"""Audit an exported Adaption CSV of candidate prompt/completion pairs."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from selection import validate


def detect_language(text):
    if any('\u0c80' <= char <= '\u0cff' for char in text):
        return 'kn-script'
    if any('\u0900' <= char <= '\u097f' for char in text):
        return 'hi-script'
    return 'latin-or-other'


def audit(path):
    counts = Counter()
    seen = set()
    issues = []
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not {'prompt', 'completion'} <= set(reader.fieldnames or []):
            raise ValueError('Expected prompt and completion columns')
        for number, row in enumerate(reader, 2):
            prompt = row['prompt'] or ''
            completion = row['completion'] or ''
            counts['rows'] += 1
            counts['language:' + detect_language(prompt)] += 1
            normalized = ' '.join(prompt.casefold().split())
            if normalized in seen:
                counts['duplicate_prompts'] += 1
                if len(issues) < 25:
                    issues.append({'line': number, 'issue': 'duplicate_prompt'})
            seen.add(normalized)
            decision, error = validate(completion)
            if error:
                counts['invalid:' + error] += 1
                if len(issues) < 25:
                    issues.append({'line': number, 'issue': error, 'completion': completion[:160]})
            else:
                counts['action:' + decision['action']] += 1
                if decision['phrase_id']:
                    counts['card:' + decision['phrase_id']] += 1
    return {'counts': dict(sorted(counts.items())), 'first_issues': issues,
            'note': 'Language is inferred from script only. This audit checks format and balance, not semantic or linguistic correctness.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('csv_path')
    args = parser.parse_args()
    print(json.dumps(audit(args.csv_path), ensure_ascii=False, indent=2))
