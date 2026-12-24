#!/usr/bin/env node
"use strict";

// Build a staging-only snapshot that adds the already verified spatial A/B/C/D
// package to the current active baseline without replacing its temporal data,
// province metrics, or legacy spatial records. This script never publishes.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");
const { isDeepStrictEqual } = require("node:util");

const root = path.resolve(__dirname, "..");
const basePath = path.join(root, "release", "snapshot.json");
const sourceDir = path.join(root, "releases", "candidate-spatial-abcd-full-grid-20261206");
const sourcePath = path.join(sourceDir, "snapshot.json");
const sourceManifestPath = path.join(sourceDir, "manifest.json");
const experimentDir = path.join(root, "results", "spatial-experiments", "gee49-abcd-20261205-v1");
const outDir = path.join(root, "releases", "candidate-v7-spatial-ui-merge-20261211");
const expectedBaseRelease = "2026-11-22T23-09-56.674884+00-00-6092fc63";
const expectedExperiment = "gee49-abcd-20261205-v1";
const cityCounts = { Antalya: 16, Erzurum: 16, "İstanbul": 17 };

function readJson(file) { return JSON.parse(fs.readFileSync(file, "utf8")); }
function sha256(file) { return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex"); }
function assertHash(actual, expected, label) {
  assert.equal(actual, expected, `${label} SHA-256 mismatch`);
}
function clone(value) { return JSON.parse(JSON.stringify(value)); }

if (fs.existsSync(outDir)) throw new Error(`Output already exists and is preserved: ${outDir}`);
const base = readJson(basePath);
const source = readJson(sourcePath);
const sourceManifest = readJson(sourceManifestPath);
const packageManifest = readJson(path.join(experimentDir, "package-manifest.json"));
const datasetManifest = readJson(path.join(experimentDir, "dataset-manifest.json"));
const experimentPointer = readJson(path.join(root, "results", "spatial-experiment-current.json"));
const packagedExperiment = readJson(path.join(experimentDir, "experiment.json"));
const cohortAudit = readJson(path.join(experimentDir, "cohort-ABCD.csv.audit.json"));

assert.equal(base.release?.id, expectedBaseRelease, "Unexpected base release; refusing to merge");
assert.equal(source.release?.id, sourceManifest.release_id, "Experiment snapshot/manifest release mismatch");
assert.equal(sourceManifest.status, "prepared-not-activated", "Experiment source is not an immutable prepared candidate");
assertHash(sha256(sourcePath), sourceManifest.snapshot_sha256, "Experiment snapshot");
assert.equal(source.release?.spatial_cell_map?.experiment_id, expectedExperiment, "Unexpected spatial experiment id");
assert.equal(packageManifest.experiment_id, expectedExperiment, "Experiment package id mismatch");
assert.equal(experimentPointer.experiment_id, expectedExperiment, "Current experiment pointer id mismatch");
assertHash(sha256(path.join(experimentDir, "package-manifest.json")), experimentPointer.package_manifest_sha256, "Current experiment package manifest");
assertHash(sha256(path.join(experimentDir, "dataset.csv")), datasetManifest.dataset_sha256, "Spatial dataset");
assert.equal(packageManifest.files?.["dataset.csv"], datasetManifest.dataset_sha256, "Package dataset hash mismatch");
assert.equal(packagedExperiment.rows_complete, 9_690, "Packaged experiment complete-case count mismatch");
assert.equal(packagedExperiment.common_cohort?.group_specific_row_filters, false, "Experiment does not declare one shared A/B/C/D cohort");
assert.match(packagedExperiment.common_cohort?.key_sha256 || "", /^[a-f0-9]{64}$/, "Common cohort key hash is missing");
assert.equal(cohortAudit.rows, 9_690, "Common cohort audit row count mismatch");
assert.equal(cohortAudit.output_sha256, sha256(path.join(experimentDir, "cohort-ABCD.csv")), "Common cohort file hash does not match its audit");
assert.equal(cohortAudit.source_dataset_sha256, datasetManifest.dataset_sha256, "Common cohort audit references a different dataset");
assert.match(packageManifest.source_experiment_sha256 || "", /^[a-f0-9]{64}$/, "Source experiment provenance hash is missing");
assert.match(packageManifest.source_dataset_manifest_sha256 || "", /^[a-f0-9]{64}$/, "Source dataset manifest provenance hash is missing");

// Check every file in the experiment's own package manifest before exposing it.
for (const [relative, expected] of Object.entries(packageManifest.files || {})) {
  const file = path.resolve(experimentDir, relative);
  if (!file.startsWith(`${path.resolve(experimentDir)}${path.sep}`)) throw new Error(`Experiment package path escapes its directory: ${relative}`);
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) throw new Error(`Experiment package file is missing: ${relative}`);
  assertHash(sha256(file), expected, `Experiment package ${relative}`);
}

const merged = clone(base);
const baseUnmodified = clone(base);
for (const city of Object.keys(cityCounts)) {
  const srcRegion = source.regions?.[city];
  const exp = srcRegion?.spatialExperiments?.find(x => x.experiment_id === expectedExperiment);
  const cells = srcRegion?.experimentCells;
  assert.ok(exp, `Verified spatial experiment is missing for ${city}`);
  assert.equal(exp.dataset_rows, 19_600, `${city}: unexpected source dataset rows`);
  assert.equal(exp.common_rows, 9_690, `${city}: unexpected common complete-case rows`);
  assert.equal(exp.scores?.length, 20, `${city}: expected 20 group/model scores`);
  assert.ok(Array.isArray(cells), `${city}: experiment cells are missing`);
  assert.equal(cells.length, cityCounts[city] * 400, `${city}: experiment cell count mismatch`);
  merged.regions[city].spatialExperiments = clone(srcRegion.spatialExperiments);
  merged.regions[city].experimentCells = clone(cells);
}
merged.release.spatial_cell_map = clone(source.release.spatial_cell_map);

const createdAt = new Date().toISOString();
const releaseId = "v7-staging-spatial-ui-merge-20261211-01";
merged.release = {
  ...merged.release,
  id: releaseId,
  created_at: createdAt,
  status: "staging-spatial-ui-candidate",
  staging_only: true,
};

// Prove the only data additions are the experiment display records and its map
// registry; all existing regions, predictions, scores, and features stay equal.
const comparison = clone(merged);
for (const release of [comparison.release, baseUnmodified.release]) {
  delete release.id;
  delete release.created_at;
  delete release.status;
  delete release.staging_only;
  delete release.spatial_cell_map;
}
for (const city of Object.keys(cityCounts)) {
  delete comparison.regions[city].spatialExperiments;
  delete comparison.regions[city].experimentCells;
}
assert.ok(isDeepStrictEqual(comparison, baseUnmodified), "Merge changed non-spatial baseline data");

const snapshotText = `${JSON.stringify(merged)}\n`;
const tempDir = `${outDir}.tmp-${process.pid}`;
fs.mkdirSync(tempDir, { recursive: false });
try {
  const tempSnapshot = path.join(tempDir, "snapshot.json");
  fs.writeFileSync(tempSnapshot, snapshotText, { flag: "wx" });
  const manifest = {
    release_id: releaseId,
    status: "prepared-not-activated",
    staging_only: true,
    created_at: createdAt,
    base_release_id: base.release.id,
    base_snapshot_sha256: sha256(basePath),
    source_experiment_release_id: source.release.id,
    source_experiment_snapshot_sha256: sha256(sourcePath),
    source_experiment_manifest_sha256: sha256(sourceManifestPath),
    experiment_id: expectedExperiment,
    experiment_dataset_sha256: datasetManifest.dataset_sha256,
    experiment_package_manifest_sha256: sha256(path.join(experimentDir, "package-manifest.json")),
    verified_experiment_files: packageManifest.files,
    shared_common_complete_case_rows: 9_690,
    grid_dataset_rows: 19_600,
    scene_count: 49,
    city_scene_counts: cityCounts,
    added_fields: ["release.spatial_cell_map", "regions.{Antalya,Erzurum,İstanbul}.spatialExperiments", "regions.{Antalya,Erzurum,İstanbul}.experimentCells"],
    preserved_baseline_equality_check: "passed",
    snapshot_sha256: sha256(tempSnapshot),
  };
  fs.writeFileSync(path.join(tempDir, "manifest.json"), `${JSON.stringify(manifest, null, 2)}\n`, { flag: "wx" });
  fs.renameSync(tempDir, outDir);
} catch (error) {
  fs.rmSync(tempDir, { recursive: true, force: true });
  throw error;
}

console.log(JSON.stringify({
  status: "prepared-not-activated",
  release_id: releaseId,
  candidate_dir: path.relative(root, outDir),
  base_release_id: base.release.id,
  base_snapshot_sha256: sha256(basePath),
  source_experiment_snapshot_sha256: sha256(sourcePath),
  snapshot_sha256: sha256(path.join(outDir, "snapshot.json")),
  experiment_id: expectedExperiment,
  cities: Object.keys(cityCounts),
  grid_rows: 19_600,
  shared_common_rows: 9_690,
  baseline_unchanged_outside_spatial_fields: true,
}, null, 2));
