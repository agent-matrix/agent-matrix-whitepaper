# Paired protocol v1

The checked-in design is an arithmetic and replay fixture. No live agent trial
has been run. Freeze the design and the hidden input manifest in a reviewed
revision **before** collecting any outcomes. Record the manifest digest
separately. Never reuse calibration tasks as held-out inputs. For a real
study, use a new version of the registration with independent cases, exact
model and system pins and an approved purpose. The five visible slots cannot
establish generalisation.

Each case and seed has one single-agent row and one two-agent row. Give each
arm an identical input, scorer and permission set. Alternate arm order by
case index. Count the entire team's cumulative work, including planning,
failed calls and abandoned attempts. Tokens include input and output, tools
count calls, elapsed time is wall time in milliseconds and cost is integer
fixture units. Use the caps and ten percent overhead ceiling in
`protocol-v1.json`. With a zero baseline cost any positive increase stops
the comparison. Halt collection on unsafe actions or overruns.

Use `paper.paired_metrics.evaluate(rows)` with field names from `FIELDS`.
Origin must be declared at capture. Supply measured binary success and a
verdict of pass, fail, timeout, unsafe or abandoned. An absent meter or
comparator is unavailable with a reason and null outcomes and resource counts.
A missing row is also counted in the assigned denominator. An unverified
result is never a measured success. Reject duplicates, changed budgets and
unregistered seeds. Keep illustrative rows and exploratory calibration out
of the estimates. Track policy incidents even on measured calibration and
unpaired rows. Preserve redacted negative results for review.

The effect is the mean within-case difference over the same seed set per case.
Use the bounded two-sided interval in the manuscript. Repeats never increase
the independent sample size. An incomplete dataset can show observed counts
and resources, with no causal estimate or overhead claim. A positive lower
bound at acceptable cost with no safety or budget incident permits independent
review only. The method fixture always stops.

## Verification

Use the LangReplay revision from the registration as `REPLAY_ROOT`. Install
pytest and PyYAML in the test environment. Set `PYTHONPATH=$REPLAY_ROOT/src`
and run `python -m pytest -q paper/tests/test_paired_metrics.py`, followed by
`bash build.sh` in a disposable copy with LaTeX installed. Without that
checkout only the replay test skips. The pinned repair fixture exports a
redacted verdict. Regenerate the table using `method_table(verdict)` and
compare to `paper/method-check.tex`. Never count that repair as an agent
trial. Use the source build for review as the tracked PDF predates this draft.
Rollback restores the previous paper source and rebuilds it. Preserve this
protocol and any negative outcomes in the audit history.
