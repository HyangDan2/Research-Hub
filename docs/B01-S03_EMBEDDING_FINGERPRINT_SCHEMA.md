# B0.1-S03 Embedding Index Fingerprint Schema v1

Status: implemented in AGCore `474686b` (`app/workspace/index_identity.py`) and AGTools `1f1096a` (`app/services/index_identity.py`). Governed by Contract Lock §4 and §4.1 and PO decision C-3.

## 1. Rules
1. The canonical document is JSON with sorted keys, separators `,` and `:` (no whitespace) and UTF-8 encoding (`ensure_ascii=False`).
2. **The full fingerprint is SHA-256 over the canonical document.** The full SHA and the canonical document are stored per index key: AGCore table `workspace_index_identity`, AGTools table `agtools_index_identity`.
3. **Index key:** `{model_id}:{dimension}:fp-{sha256[:16]}`. AGTools uses `{model}:{revision}:retrieval-v1:fp-…` for its managed index and `agtools-hash-512:512:fp-…` for its document index.
4. **Compatibility is decided on the full SHA.** The same key with a different full SHA is a collision. It fails closed and the embedder becomes unavailable (`index_identity_collision`).
5. **`REVISION_UNKNOWN` never proves identity.** A semantic identity without a declared revision carries `unverified_epoch`, which is unique per process. Its persisted vectors are never reused after a restart; the index is re-embedded instead.
6. **The identity is recomputed before every index or search use.** A profile change, a dimension change or a settings change yields a new key. Old vectors become **stale**. They are reported and kept until an explicit, audited purge.
7. **Credentials, tokens and route base URLs are never part of the document.**

## 2. Groups
| Group | Field | Source |
|---|---|---|
| A, provider | `provider_kind` | `local_hash`, `dta`, `gateway` or `remote` |
| A | `route_identity` | DTA: `dta:{route}/embedding->{model_config_id}`. Gateway: `gateway:{route}/{profile_id}@v{version}` |
| A | `endpoint_identity` | Remote only: scheme, host and port |
| A | `model_id`, `model_revision`, `dimension` | Profile (declared) or observed dimension. Revision is declared or `REVISION_UNKNOWN` |
| A | `provider_config.max_input_chars` | The embedder's input bound |
| A | `semantic` | false only for Local Hash |
| B, chunking | `parser` | local `local-text-v1`, pipeline `r2w-ingest-v1`, AGTools per file |
| B | `chunker` | `r2w-chunker-v1` |
| B | `chunk_size`, `chunk_max`, `overlap`, `chunk_unit` | 768 / 1024 / 96, AGCore estimate tokens |
| B | `preprocessing.embedding_max_input_chars` | Truncation bound |
| C, vector space | `normalization`, `storage`, `distance_metric` | `l2`, `float32+int8_l2_cache`, `cosine` |
| C | `query_input_type`, `passage_input_type` | Set only when the profile declares `input_types` |
| C | `query_prefix`, `passage_prefix` | The query template (C-1). Passages are raw |
| Guard | `unverified_epoch` | Present only when a semantic revision is unknown |

## 3. Example: the Nano route through DTA, as registered for C-1
Index key `qwen3-embedding:0.6b:1024:fp-897a7966b8eeb486`, SHA-256 `897a7966b8eeb4860af6c8919fd9465e560228a7c37938a25fa235d8d04910da`.

```json
{
  "schema": "hdai-index-fingerprint/v1",
  "provider": {
    "provider_kind": "dta",
    "route_identity": "dta:provider-adapter/embedding->qwen-embedding",
    "endpoint_identity": null,
    "model_id": "qwen3-embedding:0.6b",
    "model_revision": "ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d",
    "dimension": 1024,
    "provider_config": {
      "max_input_chars": 32000
    },
    "semantic": true
  },
  "chunking": {
    "parser": {
      "local": "local-text-v1",
      "pipeline": "r2w-ingest-v1",
      "remote": "agtools(per-file parser_version)"
    },
    "chunker": "r2w-chunker-v1",
    "chunk_size": 768,
    "chunk_max": 1024,
    "overlap": 96,
    "chunk_unit": "agcore_estimate_tokens",
    "preprocessing": {
      "embedding_max_input_chars": 32000
    }
  },
  "vector_space": {
    "normalization": "l2",
    "storage": "float32+int8_l2_cache",
    "distance_metric": "cosine",
    "query_input_type": null,
    "passage_input_type": null,
    "query_prefix": "Instruct: Given a question, retrieve passages from the documents that answer it\nQuery:{query}",
    "passage_prefix": null
  }
}
```

## 4. Consequences the operator must know
- **Changing the query template, revision, dimension, route model or chunk settings creates a new index.** The worker re-embeds everything in the background (`backfill_vectors`, one provider batch per pass). Until it finishes, hybrid search runs keyword-only with `provider_status.embedding = index_building`.
- **On the Nano, a full re-embed is costly.** The U3.0 corpus of 448 chunks took about 2,147 s of provider time, 36.8 s per batch of 8.
- **Declare the revision** (Ollama digest) and the dimension in the DTA model registration. Otherwise every AGCore restart re-embeds (rule 5). The DTA console has the fields since `12e516a`.
- **The Server Gateway `70eb0c3` profile exposes no revision.** On the Server route the identity is therefore `REVISION_UNKNOWN` and rule 5 applies. That is a PO item.
