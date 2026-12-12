# Demo incident scenarios

| Scenario | Type | What breaks | Expected ProofOps outcome |
|---|---|---|---|
| `bad_deploy` | code deploy | `apply_discount` loses its `None` check, so `/checkout` raises `TypeError` | Reproduced, fixed, proven, waits for Approve |
| `missing_value` | data deploy | a product is added without a `price`, so `/cart` raises `KeyError` | Reproduced, fixed, proven, waits for Approve |
| `wrong_config` | config deploy | `tax_rate` becomes the string `"0.18"`, so `/checkout` raises `TypeError` | Reproduced, fixed, proven, waits for Approve |
| `environment` | infrastructure | the payment provider times out | **Abstains**: "Not proven, human needed" |
