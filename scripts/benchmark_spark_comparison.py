"""Reproducibly compare Pandas and Spark city/year mean LST on a fixed CSV."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def compare(data: Path, output: Path, repeats: int = 3, master: str = "local[2]",
            driver_memory: str = "3g", expected_rows: int = 19_600) -> dict:
    data = Path(data).resolve(strict=True)
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Output is preserved; choose a new versioned path: {output}")
    if repeats < 1:
        raise ValueError("repeats must be positive")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.parent / "spark-runtime-tmp"
    temporary.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(temporary)
    os.environ["TEMP"] = str(temporary)
    os.environ["TMP"] = str(temporary)
    os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"
    os.environ["SPARK_LOCAL_DIRS"] = str(temporary)
    os.environ.setdefault("JAVA_TOOL_OPTIONS", "-XX:ActiveProcessorCount=2")

    process = psutil.Process(os.getpid())
    stop = threading.Event()
    peak_rss = [0]

    def sample_memory() -> None:
        while not stop.wait(0.1):
            try:
                group = [process, *process.children(recursive=True)]
                total = sum(child.memory_info().rss for child in group if child.is_running())
                peak_rss[0] = max(peak_rss[0], total)
            except (psutil.Error, OSError):
                continue

    monitor = threading.Thread(target=sample_memory, daemon=True)
    monitor.start()
    source_hash = digest(data)
    pandas_times: list[float] = []
    pandas_result = None
    row_count = 0
    for _ in range(repeats):
        start = time.perf_counter()
        frame = pd.read_csv(data, parse_dates=["date"])
        row_count = len(frame)
        pandas_result = (
            frame.groupby(["city", frame.date.dt.year.rename("year")])["lst"]
            .mean().reset_index().sort_values(["city", "year"]).reset_index(drop=True)
        )
        pandas_times.append(time.perf_counter() - start)
    if row_count != expected_rows:
        stop.set()
        monitor.join(timeout=2)
        raise ValueError(f"Expected {expected_rows} input rows, found {row_count}")

    from pyspark.sql import SparkSession, functions as F

    spark = None
    spark_times: list[float] = []
    spark_result = None
    session_start = time.perf_counter()
    try:
        spark = (
            SparkSession.builder.master(master)
            .appName("LST-PySpark-version-comparison")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "2")
            .config("spark.driver.memory", driver_memory)
            .config("spark.driver.maxResultSize", "512m")
            .config("spark.local.dir", str(temporary))
            .getOrCreate()
        )
        startup_seconds = time.perf_counter() - session_start
        for _ in range(repeats):
            start = time.perf_counter()
            source = spark.read.option("header", "true").csv(str(data))
            result = (
                source.groupBy("city", F.year(F.to_date("date")).alias("year"))
                .agg(F.avg(F.col("lst").cast("double")).alias("lst"))
                .orderBy("city", "year")
            )
            spark_result = result.toPandas().reset_index(drop=True)
            spark_times.append(time.perf_counter() - start)
        if len(pandas_result) != len(spark_result) or len(spark_result) != 24:
            raise AssertionError(f"Unexpected aggregate rows: Pandas={len(pandas_result)}, Spark={len(spark_result)}")
        if list(pandas_result.city) != list(spark_result.city) or list(pandas_result.year) != list(spark_result.year):
            raise AssertionError("Pandas and Spark aggregate keys differ")
        max_abs = float(np.max(np.abs(pandas_result["lst"].to_numpy() - spark_result["lst"].to_numpy())))
        if not np.allclose(pandas_result["lst"].to_numpy(), spark_result["lst"].to_numpy(), rtol=1e-9, atol=1e-9):
            raise AssertionError(f"Aggregate values differ; max_abs={max_abs}")
        spark_version = spark.version
    finally:
        if spark is not None:
            spark.stop()
        stop.set()
        monitor.join(timeout=2)

    result = {
        "status": "passed",
        "source": data.name,
        "source_sha256": source_hash,
        "source_rows": row_count,
        "operation": "group by city and year; mean observed LST",
        "aggregate_rows": len(spark_result),
        "pandas_repeats_seconds": [round(value, 4) for value in pandas_times],
        "spark_version": spark_version,
        "pyspark_version": __import__("pyspark").__version__,
        "spark_master": master,
        "spark_session_startup_seconds": round(startup_seconds, 4),
        "spark_repeats_seconds": [round(value, 4) for value in spark_times],
        "max_abs_diff": max_abs,
        "tolerance": 1e-9,
        "peak_process_tree_rss_bytes": peak_rss[0],
        "cpu_limit": "local[2]; Java ActiveProcessorCount=2" if master == "local[2]" else master,
        "memory_limit": f"spark.driver.memory={driver_memory}; process-tree RSS sampled",
    }
    temporary_file = output.with_name(f".{output.name}.tmp")
    temporary_file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary_file, output)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--master", default="local[2]")
    parser.add_argument("--driver-memory", default="3g")
    parser.add_argument("--expected-rows", type=int, default=19_600)
    args = parser.parse_args()
    result = compare(args.data, args.output, args.repeats, args.master, args.driver_memory, args.expected_rows)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
