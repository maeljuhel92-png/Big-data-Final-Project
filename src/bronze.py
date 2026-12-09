"""Pin seven Kaggle files and verify their bytes after transfer to Onyxia S3."""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

DATA = json.loads(Path(__file__).with_name("dataset.json").read_text())
URL = ("https://www.kaggle.com/api/v1/datasets/download/rohanrao/"
       "formula-1-world-championship-1950-2020?datasetVersionNumber=24")


def root():
    bucket = os.getenv("LAB_BUCKET_NAME") or os.environ["KUBERNETES_NAMESPACE"]
    return f"s3://{bucket}/f1"


def stamp(stage):
    namespace = os.getenv("KUBERNETES_NAMESPACE", "local")
    print(datetime.now(timezone.utc).isoformat(timespec="seconds"), namespace, stage, flush=True)


def aws(*args):
    endpoint = os.environ["AWS_S3_ENDPOINT"]
    if "://" not in endpoint:
        endpoint = "https://" + endpoint
    subprocess.run(["aws", "--endpoint-url", endpoint, "s3", *args], check=True)


def copy(source, destination):
    aws("cp", str(source), str(destination), "--only-show-errors")


def verify(table, content):
    if hashlib.sha256(content).hexdigest() != DATA[table]["sha256"]:
        raise ValueError(f"{table}: content differs from Kaggle version 24")


def fetch_bronze(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for table in DATA:
        path = directory / f"{table}.csv"
        copy(f"{root()}/bronze/{path.name}", path)
        verify(table, path.read_bytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, help="Existing Kaggle v24 ZIP")
    parser.add_argument("--local", type=Path, help="Extract to this local project data root")
    args = parser.parse_args()
    stamp("Bronze ingestion")
    with TemporaryDirectory() as tmp:
        archive = args.archive or Path(tmp) / "f1.zip"
        if not args.archive:
            subprocess.run(["curl", "-fsSL", "--retry", "2", URL, "-o", archive], check=True)
        directory = (args.local or Path(tmp)) / "bronze"
        directory.mkdir(parents=True, exist_ok=True)
        with ZipFile(archive) as source:
            for table in DATA:
                path = directory / f"{table}.csv"
                content = source.read(path.name)
                verify(table, content)
                path.write_bytes(content)
        if not args.local:
            for table in DATA:
                copy(directory / f"{table}.csv", f"{root()}/bronze/{table}.csv")
            fetch_bronze(Path(tmp) / "readback")
            aws("ls", f"{root()}/bronze/")
        stamp(f"Bronze verified: {len(DATA)} files, {sum(m['bytes'] for m in DATA.values())} bytes")


if __name__ == "__main__":
    main()
