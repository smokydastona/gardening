# Illustration quality and review

Automated checks are triage aids. They do not identify taxa, assess anatomical truth,
verify reference fidelity, detect every artifact or approve a candidate.

## Mechanical inspection

```sh
gardening illustrations inspect plant_illustrations/pending_review/PLANT/candidate.png \
  --output plant_illustrations/reports/candidate-inspection.json

gardening illustrations compare \
  plant_illustrations/pending_review/PLANT/candidate.png \
  plant_illustrations/reports/candidate-comparison.png \
  --reference botanical_evidence/reference-1.png \
  --reference botanical_evidence/reference-2.png
```

The report records format, portrait 2:3 shape, native dimensions, print-target threshold,
edge-variance sharpness, clear margins, mean colour/paper-tone distance and perceptual
near-duplicates. It explicitly lists species identity, anatomical correctness, lettering
and reference fidelity as not assessed. A low score or failed check is a reason for human
inspection, not evidence that a species is wrong or right.

## Comparative review

`gardening illustrations compare` creates a side-by-side sheet from the candidate and
supplied reference images. `score_candidate` applies the documented
weighted rubric and rejects critical flags, but otherwise only prioritises review. Neither
operation modifies approval metadata. Record reviewer, exact candidate, evidence snapshot,
observations and decision separately; use the normal hash-bound approval command only
after a qualified reviewer completes the checklist.

## Limitations

Refinement and upscaling commands create new candidates and preserve their parent;
sidecars record the transformation, relevant hashes, provider parameters and history.
Upscaling verifies only that the output is larger in both dimensions. It does not prove
new detail or improved quality. The implementation does not have an automated botanical
vision model or a comparative multi-provider benchmark. Never describe a candidate as
publication-ready based only on these tools.

## Added mechanical checks

`inspect_image` additionally reports alpha channel, 300-DPI metadata, JPEG blockiness, noise level
and, with `--ocr` (RapidOCR, optional), accidental lettering and watermark terms. OCR is a heuristic:
absence of hits is not proof of absence. Near-duplicates use perceptual hashing. These checks are
mechanical only; botanical fidelity is never scored automatically and every candidate stays
`botanical_review_state: pending`. Upscale/refine records state native versus interpolated
dimensions and warn that detail is not newly evidenced.
