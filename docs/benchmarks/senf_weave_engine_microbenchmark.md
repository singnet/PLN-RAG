# SENF Weave Engine Microbenchmark

This is a deterministic synthetic, service-free comparison. No LLM calls are made.
Wall times are descriptive for the recorded environment and are not regression thresholds.

## Reproduce

```bash
python scripts/benchmark_weave_engines.py --sizes 2,4 --sparsities 0.0,0.25,1.0 --sources 2 --repeats 3 --warmups 1 --top-k 3 --json-output docs/benchmarks/senf_weave_engine_microbenchmark.json --markdown-output docs/benchmarks/senf_weave_engine_microbenchmark.md
```

## Environment

- `python`: 3.10.12
- `platform`: Linux-7.3.5-arch1-1-x86_64-with-glibc2.35
- `processor`: x86_64
- `cpu_count`: 16

## Results

| Case | Engine | Hash | Order stable | Pairs | Candidates | Max residual | Fallback | Median ms | Work / cap | Matrix / cap |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| n2-s0.000-sources2 | beam | `97613f78ea90` | true | 5 | 0 | n/a | none | 0.433591 | 8 / 8192 | 36 / 65536 |
| n2-s0.000-sources2 | hierarchical | `6f96d3371df5` | true | 6 | 4 | 7.056085715717586e-08 | none | 11.504334 | 8 / 8192 | 36 / 65536 |
| n2-s0.250-sources2 | beam | `33478862d75b` | true | 4 | 0 | n/a | none | 0.464659 | 8 / 8192 | 25 / 65536 |
| n2-s0.250-sources2 | hierarchical | `25c8d5137b7a` | true | 5 | 3 | 9.678907963994732e-08 | none | 11.262346 | 8 / 8192 | 25 / 65536 |
| n2-s1.000-sources2 | beam | `b88ab533cee5` | true | 0 | 0 | n/a | none | 0.151580 | 8 / 8192 | 4 / 65536 |
| n2-s1.000-sources2 | hierarchical | `b6acc066768b` | true | 0 | 0 | n/a | no_hard_compatible_candidates | 0.095346 | 8 / 8192 | 4 / 65536 |
| n4-s0.000-sources2 | beam | `587d60012f4d` | true | 11 | 0 | n/a | none | 1.633900 | 32 / 8192 | 144 / 65536 |
| n4-s0.000-sources2 | hierarchical | `64e9b18ff1c3` | true | 12 | 8 | 8.569811416059281e-08 | none | 26.840260 | 32 / 8192 | 144 / 65536 |
| n4-s0.250-sources2 | beam | `105071e3dc0d` | true | 8 | 0 | n/a | none | 1.051573 | 32 / 8192 | 100 / 65536 |
| n4-s0.250-sources2 | hierarchical | `7f9d8128dc5f` | true | 12 | 6 | 9.678907963994732e-08 | none | 24.663938 | 32 / 8192 | 100 / 65536 |
| n4-s1.000-sources2 | beam | `b88ab533cee5` | true | 0 | 0 | n/a | none | 0.319430 | 32 / 8192 | 16 / 65536 |
| n4-s1.000-sources2 | hierarchical | `b6acc066768b` | true | 0 | 0 | n/a | no_hard_compatible_candidates | 0.246906 | 32 / 8192 | 16 / 65536 |

`Pairs` is the sum across returned top-k results. `Candidates` is hierarchical polish diagnostics; the beam engine does not expose an equivalent counter. Matrix values are conservative dense-cell upper bounds for the hierarchical Sinkhorn and assignment stages.

## Reproducibility

- Dataset SHA-256: `cdc65547b1c5aac76a6de1cb3c2c79ab7f0c67864f0e0a28fbd97c275ac55854`
- Generator SHA-256: `337281e03e89939a3b77c2eb263d860e19f68575c93a9a76cdacc3ea39fcd9f6`
- Git revision: `9c7e34726b8ce98f5f7ca46b92c61d4182af3403`
- Determinism scope: same-process repeats plus one fresh-process hash test in pytest

```json
{
  "dependencies": {
    "numpy": "2.2.6",
    "pydantic": "2.13.5",
    "pydantic-settings": "2.15.0"
  },
  "settings": {
    "senf_feature_exact_only": true,
    "senf_feature_examples_path": "data/senf_feature_examples.json",
    "senf_feature_max_features": 64,
    "senf_feature_model": null,
    "senf_feature_provider": "none",
    "senf_feature_timeout": 20.0,
    "senf_query_max_priors": 16,
    "senf_query_max_source_frames": 128,
    "senf_weave_beam_width": 32,
    "senf_weave_coarse_identity": false,
    "senf_weave_engine": [
      "beam",
      "hierarchical"
    ],
    "senf_weave_forget_fine_costs": false,
    "senf_weave_global_candidate_cap": 512,
    "senf_weave_max_cells": 65536,
    "senf_weave_max_conflict_cost": 1000000.0,
    "senf_weave_max_cost": 2.0,
    "senf_weave_max_exemplar_alternatives": 4,
    "senf_weave_max_frames": 64,
    "senf_weave_max_iterations": 200,
    "senf_weave_max_pair_candidates": 256,
    "senf_weave_max_seeds": 32,
    "senf_weave_max_transport_cost": 1000000.0,
    "senf_weave_per_source_k": 3,
    "senf_weave_require_context_match": false,
    "senf_weave_sinkhorn_regularization": 0.25,
    "senf_weave_sinkhorn_tolerance": 1e-07
  }
}
```
