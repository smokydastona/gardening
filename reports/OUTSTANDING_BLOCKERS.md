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
| Publication visual QA | **PENDING — 0 / 1,978 human-inspected pages** | A qualified human reviewer must inspect pages and record findings; rendered or AI-screened pages do not count |
| Hosted CI | **NOT VERIFIED** | CPU CI run `46478190014`, Build Encyclopedia run `46478190078`, and Auto-rebuild run `46478190045` returned `action_required` on tested commit `78e38f62fb56960776ab3885da6e505c45fb479f`. An authorized GitHub action or administrator must enable the runs; this session cannot claim success |
| Repository architecture | **PARTIAL** | The requested full directory migration is unfinished. Source, research, data, editorial files, and compatibility entry points remain at legacy paths where consumers depend on them |
| File dependency/reference graph | **PARTIAL** | Current and historical inventories contain hashes, blobs, classifications, and dispositions, but do not yet map every consumer, import, link, and workflow dependency |
| Redundancy audit | **PARTIAL** | Duplicate candidates are inventoried; no historical/source files were deleted. A complete independent reconciliation of all duplicate documentation and generated artifacts remains |
| Fresh dependency bootstrap | **PARTIAL** | The locked dependency set passed installation and `pip check`; clean-checkout build/tests used that validated environment rather than a newly created isolated environment |
| Lint and formatting | **NOT CONFIGURED** | No repository lint or formatter configuration exists; compile/import checks and the complete test suite passed |

The current release decision is **NOT READY**. Neither successful builds nor
rendered previews constitute scientific verification, editorial approval, rights
clearance, human inspection, or publication approval.
