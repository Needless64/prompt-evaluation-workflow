"""E2E over all synthetic events: valid, invalid, failure, repeat."""
import json
import os
import tempfile
from pathlib import Path
from workflow import PromptEvalWorkflow


def _write_samples(tmpdir):
    samples = {
        "events": [
            {"id": "evt-valid", "kind": "valid",
             "input_text": "Explain bounded retries in HTTP clients.", "prompt_id": "prompt-a"},
            {"id": "evt-valid-b", "kind": "valid",
             "input_text": "Explain bounded retries in HTTP clients.", "prompt_id": "prompt-b"},
            {"id": "evt-invalid", "kind": "invalid",
             "input_text": None, "prompt_id": "prompt-a"},
            {"id": "evt-failure", "kind": "failure",
             "input_text": "trigger simulated connector failure", "prompt_id": "prompt-a"},
            {"id": "evt-repeat", "kind": "repeat",
             "input_text": "Explain bounded retries in HTTP clients.", "prompt_id": "prompt-a"},
        ]
    }
    p = Path(tmpdir) / "samples.json"
    p.write_text(json.dumps(samples), encoding="utf-8")
    return p


def test_e2e_all_events():
    with tempfile.TemporaryDirectory() as tmpdir:
        samples_path = _write_samples(tmpdir)
        samples = json.loads(samples_path.read_text())["events"]
        os.environ["APPROVE_EXTERNAL_ACTIONS"] = "0"
        wf = PromptEvalWorkflow(config_dir="config", log_dir=os.path.join(tmpdir, "logs"))

        results = [wf.run(s) for s in samples]
        by_id = {r.event_id: r for r in results}

        assert by_id["evt-valid"].status == "ok"
        assert by_id["evt-valid"].score is not None
        assert by_id["evt-valid-b"].status == "ok"
        assert by_id["evt-invalid"].status == "invalid"
        assert by_id["evt-invalid"].score is None
        assert by_id["evt-invalid"].error_code == "EMPTY_INPUT"
        assert by_id["evt-failure"].status == "failed"
        assert by_id["evt-failure"].error_code == "SIMULATED_CONNECTOR_FAILURE"
        assert by_id["evt-failure"].attempts == 4
        assert by_id["evt-repeat"].status == "ok"

        assert by_id["evt-valid"].score == by_id["evt-repeat"].score
        assert os.getenv("APPROVE_EXTERNAL_ACTIONS") == "0"
