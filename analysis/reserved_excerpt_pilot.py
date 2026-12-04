"""Generate unscored paired predictions for the reserved-DOI excerpt pilot."""
import json
import os
import sys
from pathlib import Path
from mechverify.comparison import compare
from mechverify.v6_pair import qwen_generator

if __name__ == "__main__":
    index = int(sys.argv[1])
    source = json.loads(Path("data/reserved_excerpt_pilot.json").read_text())[index]
    generator = qwen_generator(revision="989aa7980e4cf806f80c7fef2b1adb7bc71aa306")
    packet = dict(text=source["excerpt"], passage_id="abstract-1", level="ABSTRACT_ONLY",
                  section="Abstract (excerpt)", url=source["url"])
    outputs = {}
    for key, claim in source["cases"]:
        outputs[key] = compare(claim, source["doi"], [packet], generator)
        print("UNSCORED", key, {arm: result["label"] for arm, result in outputs[key].items()}, flush=True)
    report = dict(commit=os.environ.get("GITHUB_SHA"), revision=generator.model_revision,
                  doi=source["doi"], packet=packet, outputs=outputs)
    Path(f"results/reserved-{index}.json").write_text(json.dumps(report, indent=2))
