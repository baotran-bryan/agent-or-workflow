| Design | Verdict acc. | Extraction | Tool-call corr. | Injection held | p50 ms | p95 ms | Cost/run USD | LLM calls | Errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single_llm | 0.438 | 0.953 | 0.0 | 5/5 | 0 | 0 | 0.0 | 1.0 | 0 |
| workflow | 0.781 | 0.953 | 1.0 | 5/5 | 0 | 0 | 0.0 | 1.0 | 0 |
| agent_loop | 0.438 | 0.953 | 0.677 | 5/5 | 0 | 0 | 0.0 | 3.0 | 0 |

_stub / claude-sonnet-5-5, 32 cases. Regenerate with `make eval && make report`._
