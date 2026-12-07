# Component licenses

The repository's [MIT license](../LICENSE) applies to original project code and
documentation. Separately obtained models and runtimes carry their own terms.

| Component | Published terms | Release handling |
| --- | --- | --- |
| Original SmartSummarize code | MIT | See the root license. |
| Qwen3.5 4B upstream weights | Apache 2.0 | [Upstream license](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE) |
| Unsloth Qwen3.5 4B GGUF, revision `e87f176479d0855a907a41277aca2f8ee7a09523` | Apache 2.0 in the exact repository revision's metadata | Use the pinned `Qwen3.5-4B-UD-Q4_K_XL.gguf` separately. [Pinned quantization](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/e87f176479d0855a907a41277aca2f8ee7a09523) |
| llama.cpp `b13046` | MIT | Separate local runtime. [Pinned runtime license](https://github.com/ggml-org/llama.cpp/blob/b13046/LICENSE) |
| mT5 XL-Sum checkpoint from the XL-Sum project | Upstream specifies non-commercial research under CC BY-NC-SA 4.0 | Separate research-only opt-in. [XL-Sum terms](https://github.com/csebuetnlp/xl-sum#license) |

No model weights or runtime binaries are bundled. If a future distribution
bundles the quantization, review upstream license, notice, attribution, and
modification-marking requirements for that distribution. The pinned Hub model card declares Apache 2.0 and links directly to the upstream
Qwen3.5 4B license. A separate quantizer LICENSE or NOTICE file was not found
in that pinned tree.
