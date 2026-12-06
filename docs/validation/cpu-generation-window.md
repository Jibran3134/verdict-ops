# CPU generation cutoff observed in live delivery

Jenkins 23 completed application smoke after fixing its baseline-only wait.
However, the saved local responses show a separate serving failure: a 2,318-token
prompt took 91.436 seconds and emitted only 22 tokens; the second attempt took
91.377 seconds and emitted one token. Both responses were truncated JSON at the
runtime's 90-second generation limit. This diagnosis uses retained run
`run_328c9edaf255af072657`, not new inference or training.

Give generation a finite 180 seconds, local HTTP 200 seconds and its RPC caller
240 seconds. Two-dimension group callers allow 1,500 seconds; validators allow
1,560 seconds. Busy admission, greedy decoding, repetition penalty 1.0, maximum
completion tokens and bounded retries are unchanged. Frozen data and weights are
unchanged. The end-to-end smoke remains bounded separately.

This is a correction to an observed CPU cutoff, not a claim of higher accuracy or
guaranteed successful JSON. A live result with the revised image must be recorded
before making either claim. Longer contexts can still be slow.

The same run also encountered Groq HTTP 429 on its daily token allowance. Its
provider messages reported about 198k of a 200k daily allowance already used.
Quota rejection is distinct from schema/model quality. Do not repeatedly call an
exhausted provider, change the frozen test result, or replace the student's key.
