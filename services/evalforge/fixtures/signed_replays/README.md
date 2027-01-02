# Signed reference replays (DRL-019)

**DRL-019** was the work item that packaged success and degraded Atticus runs
as signed recordings. It is merged. What exists is a **prototype**: fixture
packages for local/CI verification, published on GitHub Pages at
https://chris-dewitt.github.io/DeWitt-Research-Lab/

Signatures use a published demo HMAC key (`drl-fixture-replay-v1`),
not a production signing identity.

Qwen3.5 9B planned both runs. In the degraded one FedLens was taken down on purpose. Each
manifest names the exact model file, its settings, the machine and the commit.
`live_at_capture` is always `false`, because the evidence comes from fixtures.

Make them again with `scripts/record_reference_replays.py`.

Verify with:

```bash
uv run pytest tests/evalforge/test_signed_replays.py -q
```

