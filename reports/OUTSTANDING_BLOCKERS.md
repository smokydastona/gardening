# Outstanding blockers

These are real review and acceptance gaps, not build failures. Counts come from
the current generated dashboard and evidence registers.

| Area | Current status | Remaining action |
|---|---|---|
| Plant science and taxonomy | **PENDING — 0 / 137 verified** | Complete evidence-backed review; preserve unverified states until supported |
| Calendar recommendations | **PENDING — 0 / 359 resolved** | Review each transcription and recommendation against source pages |
| Botanical illustrations | **NOT APPROVED — 0 approved** | Resolve identity, provenance, rights, and human review for each candidate |
| Educational figures | **NOT APPROVED — 0 / 36 approved** | Complete source, accessibility, and human publication review |
| Historical image archive | **NOT APPROVED — 0 / 70 approved** | Identity, provenance, licensing, and suitability remain unresolved; hashes and archive access are verified |
| Publication visual QA | **PENDING — 0 / 2,516 human-inspected pages** | A qualified human reviewer must inspect all 2,516 pages and record findings; rendered or AI-screened pages do not count |
| Hosted CI | **NOT VERIFIED** | CPU CI run `46493201228` and Auto-rebuild run `46493200587` returned `action_required` on commit `42861da3698a7c4e90069111d41fc9675c29e737`; Build Encyclopedia has no run at that commit. An authorized GitHub action or administrator must enable the runs; this session cannot claim success |
| Repository architecture | **PARTIAL** | Publication and historical classification are complete. Root source, research, data, editorial, and compatibility files remain at legacy paths because existing validators and wrappers depend on repository-relative paths; moving them requires a larger consumer-by-consumer migration |
| File dependency/reference graph | **PASS** | `reports/DEPENDENCY_GRAPH.json` maps Python imports, Markdown links, workflow actions, and tracked-file workflow references |
| Redundancy audit | **PASS for detection** | `reports/REDUNDANCY_AUDIT.json` and `reports/DUPLICATE_FILES.csv` record 712 exact payload groups and one exact duplicate documentation pair. No evidence or source file was deleted |
| Fresh dependency bootstrap | **PASS** | A new Python 3.12 venv installed `requirements.lock.txt`, passed `pip check`, and passed all 312 tests |
| Lint and formatting | **PASS** | Ruff lint and format checks pass for `src`, `scripts`, `tests`, and root build/entry scripts |

The current release decision is **NOT READY**. Neither successful builds nor
rendered previews constitute scientific verification, editorial approval, rights
clearance, human inspection, or publication approval.
