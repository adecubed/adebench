## Why this adapter

AI-Memory-Book currently has no adebench adapter. This adds a native, model-free
baseline so its normal lexical recall can be tested with the same unchanged
public Core harness as other memory systems.

## Changes

- An opt-in adapter with the ordinary native CLI text door and unchanged
  provider defaults; importing adebench does not require the optional provider.
- A fresh-store importer preserving original source text, role pairs and
  supplied dates without using public questions, answers, original IDs or
  supersession labels to guide retrieval.
- A hash-pinned six-run controller and six boundary tests on authored data.
- Three fresh public builds per set, all raw reports, upstream-generated
  repeat summaries and median reference reports.

Core means are **37.9 / 55 on quick** and **38.8 / 55 on public2**, with identical
scores across each set's three builds. There are 129 PASS and 69 FAIL scored
checks, zero ERROR and zero SKIP in the complete recovery cohort. Four optional
sections are unmeasured; this is 55 / 100 coverage. The write-back diagnostic
fails 2 / 2 checks in every run and remains unscored.

One earlier cohort was interrupted by a host `ENOSPC` error after four complete
runs. Its failed attempt and partial cohort are retained and explicitly
disclosed. A single complete new cohort was authorized before execution,
using unchanged frozen source/data and a disk-space watchdog. Results are
not mixed across cohorts and no best-run selection is performed.

The local pre-execution source receipt is
`5cd9e725b4478267e21040151f282c33428af3a5`, provider commit
`54b9f8b5e46ddbbaf9710fc5673bf009577af4b8`, evaluator commit
`2ef759546acca3a54c803da0aad80f537ac1dafc`. Six adapter/summary tests passed with
zero skips before public evaluation; preflight and postflight identities match.
The local source receipt and recovery-policy receipt
`e51e5348b3b7aa92b4f915e7c622a4a91d5976d0` were created in the audit checkout.
They are not hosted GitHub commits or an externally timestamped preregistration.
The committed SHA256 plan, before/after receipts, complete reports and
interruption history are the reviewable evidence in this submission.

The report README documents all defaults, unsupported features, failures,
reproduction commands and the infrastructure recovery. No model/API service
or account is required to reproduce this adapter. No board registration,
existing score, evaluator or private holdout is changed. Organizer acceptance
and independent holdout validation are pending; no ranking is claimed.
