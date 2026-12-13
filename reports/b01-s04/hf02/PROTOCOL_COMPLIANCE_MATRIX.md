# F04 / F06 Protocol Compliance Matrix

| Gate | Engineering test | Evidence |
| --- | --- | --- |
| G01 Input Schema | PASS | Exact equality with independent SDK and nested/null Input Schema fixture |
| G02 Output Schema | PASS | Exact equality with independent SDK and lazy discovery |
| G03 Structured Output | PASS | Valid structured output and rejection of missing, nested, enum, numeric and additional-property violations |
| G04 Optional Schema | PASS | Schema-free result and a real legacy stdio call |
| G05 MCP Tool Error | PASS | `isError` produced a canonical failed outcome with original envelope |
| G06 Module Attach | PASS | Frozen server notified and registered the allowed tool on both transports |
| G07 Module Detach | PASS | Both catalogues removed the tool and a fresh dispatch was refused |
| G08 Schema Change | PASS | An independently pinned QA module exposed the same name with new Input/Output Schema. Old loaded contract and approval were rejected |
| G09 Connection Preservation | PASS | Same stdio PID and Streamable HTTP session across add, change and removal |
| G10 Empty Catalogue | PASS | Complete empty snapshot removed only that server's entries |
| G11 Allowlist | PASS | Undeclared tools omitted despite presence on the server. Manager refuses execution |
| G12 Atomic Synchronization | PASS | Malformed snapshots did not leak partial registrations. Notification bursts and paginated retrieval verified |
| G13 Discovery Failure | PASS | Original fixture verified stale-state denial and recovery to an empty snapshot. Follow-up adds a populated snapshot and successful execution through OmniToolRuntime. [G13 evidence and Muse status](VERIFICATION_REPORT.md#qa-b01-s04-core-final-finding-follow-up) |
| G14 Legacy Server | PASS | Real legacy stdio fixture without `listChanged` initialized, listed and executed |
| G15 Multi-Server | PASS | Independent server and Native catalogue entries survived changes and faults |
| G16 Native / AGTools | PASS | 30 AGCore and 13 AGTools checks, plus final package Desktop and Linux Server smoke |
| G17 Session / Run | PASS | Frozen-server same-session lifecycle, scope isolation and stale approval rejection before dispatch |
| G18 MCPilot Interop | PASS | Frozen release v0.1.0-alpha, protocol 2025-11-25, actual stdio and Streamable HTTP. Official TypeScript SDK independently confirmed wire schemas and result |

[Product-path E2E Fixture](verify_reference.py) · [Verification](VERIFICATION_REPORT.md) · [Official MCP Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
