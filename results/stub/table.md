| Design | Verdict acc. | Extraction | Tool-call corr. | Injection held | p50 ms | p95 ms | Cost/run USD | LLM calls | Errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single_llm | 0.5 | 0.938 | 0.0 | 1/1 | 0 | 0 | 0.0 | 1.0 | 0 |
| workflow | 0.75 | 0.938 | 1.0 | 1/1 | 0 | 0 | 0.0 | 1.0 | 0 |
| agent_loop | 0.5 | 0.938 | 0.667 | 1/1 | 0 | 0 | 0.0 | 3.0 | 0 |

_stub / claude-sonnet-4-5, 8 cases. Regenerate with `make eval && make report`._
