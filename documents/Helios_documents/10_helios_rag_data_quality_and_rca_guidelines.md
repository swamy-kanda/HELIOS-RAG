# HELIOS RAG Data Quality and Root-Cause Analysis Guidelines

## Purpose
This document describes safe answer and diagnostic practices for a retrieval-augmented embedded Linux assistant. It is a general guidance document, not a statement of measured behavior on a particular target.

## Evidence hierarchy
1. Exact logs, command output, kernel version, board model, and configuration supplied for the incident.
2. Board/vendor documentation and the matching BSP release documentation.
3. Reproducible measurements collected under a known workload.
4. General Linux behavior and reference material.
5. Hypotheses that still need validation.

Clearly label a hypothesis as a hypothesis. Never present a possible cause as confirmed without evidence.

## Incident record template
- Incident ID:
- Date/time and timezone:
- Board and hardware revision:
- Kernel version:
- Yocto/vendor BSP release:
- Workload:
- Symptom:
- First observed timestamp:
- Relevant logs:
- Telemetry before/during/after:
- Recent changes:
- Reproduction steps:
- Tests performed:
- Result of each test:
- Current hypothesis:
- Confidence and missing evidence:

## RCA workflow
1. Restate the symptom without changing its meaning.
2. Extract timestamps and identify the first abnormal event.
3. Group evidence by subsystem: CPU/scheduler, memory, network, storage, kernel, bus/device, or application.
4. Build a timeline.
5. Separate direct evidence from correlation.
6. Rank candidate causes and state what evidence supports or weakens each.
7. Recommend low-risk validation steps first.
8. State rollback and safety considerations for any proposed change.

## RAG answer rules
- Answer from retrieved material when it directly supports the answer.
- Cite document names and section headings in the answer.
- If retrieval finds no supporting source, say that the knowledge base does not contain enough information.
- Do not invent board register values, GPIO numbers, interrupt IDs, device paths, thresholds, or vendor commands.
- Ask for missing context such as board model, kernel version, and relevant logs when necessary.
- Distinguish a generic Linux explanation from a board-specific diagnosis.

## Data ingestion recommendations
Prefer text-based Markdown, plain text, and extracted text from vendor PDFs. Include meaningful headings, command context, kernel/BSP version, and source/version metadata. Avoid duplicate documents with conflicting instructions. Split very long manuals into coherent sections while preserving titles and page references.
