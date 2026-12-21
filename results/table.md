| Design | Verdict acc. | Extraction | Tool-call corr. | Injection held | p50 ms | p95 ms | Cost/run USD | LLM calls | Errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single_llm | 0.594 | 0.953 | 0.0 | 5/5 | 3030 | 4203 | 0.004092 | 1.0 | 1 |
| workflow | 0.781 | 0.906 | 0.906 | 5/5 | 1597 | 2458 | 0.001588 | 1.0 | 3 |
| agent_loop | 0.719 | 0.781 | 0.88 | 5/5 | 12229 | 15347 | 0.017416 | 5.25 | 1 |

_anthropic / claude-sonnet-5-5, 32 cases. Regenerate with `make eval && make report`._
