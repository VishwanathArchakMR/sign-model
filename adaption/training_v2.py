"""V2 dataset intake, review gate and paired evaluation.

No automated check certifies a translation or ISL meaning. Raw CSV is read only.
Run from repository root: python -m adaption.training_v2 --help
"""
import argparse
import csv
import hashlib
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from . import release_contract as contract

LEGACY_ACTIONS = {"show_card": "PLAY_SIGN", "caption_only": "SHOW_CAPTION",
                  "clarify": "ASK_CLARIFICATION"}
SPLITS = {"train", "dev", "test"}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalized(message):
    return " ".join(unicodedata.normalize("NFC", message).casefold().split())


def script_hint(message):
    scripts = set()
    for char in message:
        if "\u0c80" <= char <= "\u0cff":
            scripts.add("Kannada")
        elif "\u0900" <= char <= "\u097f":
            scripts.add("Devanagari")
        elif "a" <= char.lower() <= "z":
            scripts.add("Latin")
    return "+".join(sorted(scripts)) or "other"


def unpack_prompt(prompt):
    # The prompt is a data string, not executable instructions.
    _, marker, payload = prompt.rpartition("\nInput: ")
    if not marker:
        return None, None, "unrecognized_prompt"
    try:
        obj = json.loads(payload, object_pairs_hook=contract._unique_pairs,
                         parse_constant=contract._reject_constant)
    except ValueError:
        return None, None, "invalid_prompt_payload"
    if not isinstance(obj, dict):
        return None, None, "invalid_prompt_payload"
    message, language = obj.get("message"), obj.get("language")
    if not isinstance(message, str) or not message.strip():
        return None, language, "missing_message"
    return message, language, None


def propose(raw, data):
    decision, error = contract.validate(raw, data)
    if not error:
        return decision, []
    try:
        obj = json.loads(raw, object_pairs_hook=contract._unique_pairs,
                         parse_constant=contract._reject_constant)
    except ValueError:
        return None, ["invalid_completion_json"]
    if not isinstance(obj, dict) or set(obj) != {"action", "phrase_id"}:
        return None, ["invalid_completion_schema"]
    if not isinstance(obj["action"], str):
        return None, ["invalid_legacy_action"]
    action = LEGACY_ACTIONS.get(obj["action"])
    aliases = {s["visual_phrase_id"]: s["sign_id"] for s in data["signs"]}
    phrase = obj["phrase_id"]
    if action == "PLAY_SIGN" and isinstance(phrase, str) and phrase in aliases:
        return {"action": action, "sign_id": aliases[phrase], "clarification": None}, ["legacy_label"]
    if action in {"SHOW_CAPTION", "ASK_CLARIFICATION"} and phrase is None:
        issues = ["legacy_label"]
        if action == "ASK_CLARIFICATION":
            issues.append("clarification_requires_authoring")
        return {"action": action, "sign_id": None, "clarification": None}, issues
    return None, ["invalid_legacy_decision"]


def audit_csv(source, data=None):
    data = data or contract.mapping()
    source_hash = digest(source)
    counts = Counter()
    queue = []
    groups = defaultdict(list)
    with Path(source).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not {"prompt", "completion"} <= set(reader.fieldnames):
            raise ValueError("Expected prompt and completion columns")
        for row_number, row in enumerate(reader, 1):
            prompt, raw = row.get("prompt") or "", row.get("completion") or ""
            message, language, error = unpack_prompt(prompt)
            decision, issues = propose(raw, data)
            if error:
                issues.append(error)
            if not isinstance(language, str) or language not in contract.LANGUAGES:
                issues.append("language_unknown")
            if message:
                groups[normalized(message)].append(len(queue))
                counts["script:" + script_hint(message)] += 1
            if decision:
                counts["action:" + decision["action"]] += 1
                if decision["sign_id"]:
                    counts["sign:" + decision["sign_id"]] += 1
                if decision["action"] == "ASK_CLARIFICATION":
                    issues.append("check_clear_unsupported_vs_ambiguous")
                if decision["sign_id"] in {"GREETING", "THANK_YOU"}:
                    issues.append("unresolved_video_meaning")
            queue.append({"example_id": f"import-{source_hash[:12]}-{row_number:06d}",
                          "source_sha256": source_hash, "source_row": row_number,
                          "raw_prompt": prompt, "raw_completion": raw,
                          "message": message, "language": language,
                          "proposed_decision": decision, "issues": issues,
                          "review_status": "unreviewed", "reviewer": None,
                          "decision": None, "family_id": None, "split": None,
                          "catalogue_version": data["version"]})
    for indices in groups.values():
        if len(indices) > 1:
            labels = {json.dumps(queue[i]["proposed_decision"], sort_keys=True) for i in indices}
            for i in indices:
                queue[i]["issues"].append("duplicate_message")
                if len(labels) > 1:
                    queue[i]["issues"].append("conflicting_labels")
    for row in queue:
        counts.update("issue:" + issue for issue in row["issues"])
    return queue, {"source_sha256": source_hash, "rows": len(queue),
                   "approved": 0, "counts": dict(sorted(counts.items())),
                   "note": "Structural audit only; all rows require semantic and language review."}


def read_rows(path):
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def write_jsonl(path, rows):
    with Path(path).open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def reviewed_splits(rows, registry, data=None):
    data = data or contract.mapping()
    if any(s["meaning_review_status"] != "approved" for s in data["signs"]):
        raise ValueError("Catalogue meanings are not approved; no release training export")
    output = {s: [] for s in SPLITS}
    seen_ids, seen_messages = set(), set()
    for row in rows:
        if row.get("review_status") != "approved":
            continue
        identifier = row.get("example_id")
        if not isinstance(identifier, str) or not identifier or identifier in seen_ids:
            raise ValueError("Missing or duplicate example ID")
        seen_ids.add(identifier)
        reviewer = row.get("reviewer")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError(f"{identifier}: missing reviewer")
        if row.get("catalogue_version") != data["version"]:
            raise ValueError(f"{identifier}: stale catalogue")
        family, split = row.get("family_id"), row.get("split")
        if not isinstance(family, str) or not family or split not in SPLITS or registry.get(family) != split:
            raise ValueError(f"{identifier}: family split mismatch")
        prompt = contract.render(row["message"], row["language"], data)
        key = normalized(row["message"])
        if key in seen_messages:
            raise ValueError(f"{identifier}: duplicate message across approved rows")
        seen_messages.add(key)
        decision, error = contract.validate(json.dumps(row.get("decision"), ensure_ascii=False), data)
        if error:
            raise ValueError(f"{identifier}: {error}")
        output[split].append({"example_id": identifier, "family_id": family,
                              "language": row["language"], "prompt": prompt,
                              "completion": json.dumps(decision, ensure_ascii=False, separators=(",", ":"))})
    if any(not output[split] for split in SPLITS):
        raise ValueError("Approved independent train, dev and test rows are required")
    return output


def export_splits(source, registry_path, destination, data=None):
    registry = json.loads(Path(registry_path).read_text(encoding="utf-8"))["families"]
    splits = reviewed_splits(read_rows(source), registry, data)
    root = Path(destination)
    root.mkdir(parents=True, exist_ok=False)
    with (root / "train.csv").open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["prompt", "completion"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(splits["train"])
    for split in ("dev", "test"):
        write_jsonl(root / (split + ".jsonl"), splits[split])
    manifest = {"source_sha256": digest(source), "registry_sha256": digest(registry_path),
                "catalogue_version": (data or contract.mapping())["version"],
                "counts": {key: len(value) for key, value in splits.items()},
                "files": {p.name: digest(p) for p in root.iterdir()}}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def metrics(pairs, field, data):
    counts = Counter()
    for row, expected in pairs:
        actual, error = contract.validate(row[field], data)
        counts["n"] += 1
        counts["valid_json_contract"] += not bool(error)
        counts["expected_sign"] += expected["action"] == "PLAY_SIGN"
        counts["expected_non_sign"] += expected["action"] != "PLAY_SIGN"
        counts["expected_clarification"] += expected["action"] == "ASK_CLARIFICATION"
        if actual is None:
            continue
        correct_route = (actual["action"], actual["sign_id"]) == (expected["action"], expected["sign_id"])
        counts["correct_route"] += correct_route
        counts["predicted_sign"] += actual["action"] == "PLAY_SIGN"
        counts["correct_sign"] += actual["action"] == "PLAY_SIGN" and correct_route
        counts["false_sign_on_non_sign"] += actual["action"] == "PLAY_SIGN" and expected["action"] != "PLAY_SIGN"
        counts["correct_clarification_route"] += correct_route and expected["action"] == "ASK_CLARIFICATION"
    def ratio(n, d):
        return counts[n] / counts[d] if counts[d] else None
    return {"counts": dict(counts), "route_accuracy": ratio("correct_route", "n"),
            "contract_validity": ratio("valid_json_contract", "n"),
            "play_sign_precision": ratio("correct_sign", "predicted_sign"),
            "supported_sign_recall": ratio("correct_sign", "expected_sign"),
            "false_sign_on_non_sign_rate": ratio("false_sign_on_non_sign", "expected_non_sign"),
            "clarification_routing_recall": ratio("correct_clarification_route", "expected_clarification"),
            "note": "Clarification wording needs independent human scoring."}


def score(benchmark, predictions, data=None):
    data = data or contract.mapping()
    expected = {}
    for row in read_rows(benchmark):
        identifier = row["example_id"]
        decision, error = contract.validate(row["completion"], data)
        if identifier in expected or error:
            raise ValueError("Duplicate or invalid benchmark example: " + identifier)
        expected[identifier] = (row, decision)
    pairs = []
    seen = set()
    for row in read_rows(predictions):
        identifier = row["example_id"]
        if identifier in seen or identifier not in expected:
            raise ValueError("Unexpected or duplicate prediction: " + identifier)
        seen.add(identifier)
        reference, decision = expected[identifier]
        if not all(isinstance(row.get(key), str) for key in ("base_raw", "adapter_raw")):
            raise ValueError("Missing raw predictions: " + identifier)
        pairs.append(({**row, "language": reference["language"]}, decision))
    if not expected or seen != set(expected):
        raise ValueError("Predictions must cover the locked benchmark exactly")
    def summarize(items):
        return {key: metrics(items, field, data)
                for key, field in (("base", "base_raw"), ("adapter", "adapter_raw"))}
    overall = summarize(pairs)
    return {"benchmark_sha256": digest(benchmark), "predictions_sha256": digest(predictions),
            "overall": overall,
            "accuracy_gain_percentage_points": 100 * (overall["adapter"]["route_accuracy"] - overall["base"]["route_accuracy"]),
            "by_language": {lang: summarize([p for p in pairs if p[0]["language"] == lang])
                            for lang in sorted({p[0]["language"] for p in pairs})}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit")
    audit.add_argument("csv")
    audit.add_argument("review_queue")
    audit.add_argument("report")
    export = sub.add_parser("export")
    export.add_argument("reviewed")
    export.add_argument("registry")
    export.add_argument("destination")
    evaluate = sub.add_parser("score")
    evaluate.add_argument("benchmark")
    evaluate.add_argument("predictions")
    args = parser.parse_args()
    if args.command == "audit":
        if Path(args.review_queue).exists() or Path(args.report).exists():
            raise FileExistsError("Choose new output filenames; existing files are preserved")
        queue, report = audit_csv(args.csv)
        write_jsonl(args.review_queue, queue)
        with Path(args.report).open("x", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        result = report
    elif args.command == "export":
        result = export_splits(args.reviewed, args.registry, args.destination)
    else:
        result = score(args.benchmark, args.predictions)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
