import argparse
import hashlib
import json
import os
import platform

import mlflow
from mlflow import MlflowClient

from pipeline.release import ROOT, ARTIFACTS, evaluate, prepare
from prompts import registry_template


def track(version):
    report = evaluate(prepare(version))
    snapshot = json.loads((ARTIFACTS/f"{version}.json").read_text(encoding="utf-8"))
    metadata = json.loads((ARTIFACTS/"experiment.json").read_text(encoding="utf-8"))
    previous = json.loads((ARTIFACTS / f"{version}-mlflow.json").read_text(encoding="utf-8"))
    source_id = previous.get("source_run_id", previous["run_id"])
    prompt = registry_template(version)
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{ROOT.as_posix()}/.local/mlflow.db"))
    experiment = "book-scripts-course"
    mlflow.set_experiment(experiment)
    client = MlflowClient()
    with mlflow.start_run(run_name=version) as run:
        rid = run.info.run_id
        mlflow.log_params(dict(prompt_version=version, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                               model=metadata["model"], model_digest=metadata["ollama_digest"],
                               seed=42, temperature=0, max_output_tokens=640, context_tokens=4096,
                               top_k=(1 if version in {"v5","v6"} else 5), search=snapshot["version"]["search"]))
        mlflow.set_tags(dict(evaluation="saved_responses", source_run_id=source_id,
                             grades_sha256=report["grades_sha256"], eval_sha256=report["eval_sha256"], book_sha256=metadata["book_sha256"],
                             answers_sha256=report["answers_sha256"], service_python=metadata["service_python"],
                             code_commit=metadata["code_commit"], tracking_python=platform.python_version()))
        ms=[r["latency_ms"] for r in snapshot["records"]]
        mlflow.log_metrics(dict(score=report["total"], fraction=report["fraction"], passed=int(report["passed"]),
                                mean_latency_ms=sum(ms)/len(ms), max_latency_ms=max(ms)))
        for name in (f"{version}.json", f"{version}-grades.json", "experiment.json"):
            mlflow.log_artifact(str(ARTIFACTS/name))
        for file in ("eval/cases.csv", "eval/rubric.md", "requirements-service.txt"):
            mlflow.log_artifact(str(ROOT/file))
        registered=client.register_prompt("book-scenario", prompt,
            commit_message=f"{version}: {report['total']}/8",version_metadata={"run_id":rid, "version":version})
        client.log_prompt(rid, registered)
        if report["passed"]:
            client.set_prompt_alias("book-scenario","release",registered.version)
        summary = dict(version=version, run_id=rid, source_run_id=source_id,
                       evaluation="saved_responses", experiment_id=run.info.experiment_id,
                       registry_version=registered.version, metric=report["fraction"],
                       passed=report["passed"])
        print(json.dumps(summary))
        return rid


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("version",choices=["v1","v2","v3","v4","v5","v6"])
    track(parser.parse_args().version)
