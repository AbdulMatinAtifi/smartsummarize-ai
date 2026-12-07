"""Run isolated CPU comparisons on original release challenge passages."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen

from src.languages import LANGUAGES

MODEL = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"
GGUF_MODEL = "Qwen/Qwen3-1.7B-GGUF"
GGUF_REVISION = "90862c4b9d2787eaed51d12237eafdfe7c5f6077"
CORPUS = (
    Path(__file__).resolve().parents[1] / "examples" / "release_challenge_passages.json"
)


def messages_for(passage: dict, *, pashto_prompt: bool = False) -> list[dict[str, str]]:
    language = LANGUAGES[passage["language"]].name
    if pashto_prompt and passage["language"] == "ps":
        return [
            {"role": "system", "content": (
                "د لاندې متن اصلي خبر په یوه لنډه او بشپړه پښتو جمله کې ولیکئ. "
                "یوازې د متن پر معلوماتو تکیه وکړئ. "
                "نومونه، ځایونه، شمېرې او نېټې مه بدلوئ. "
                "یوازې لنډیز ولیکئ."
            )},
            {"role": "user", "content": passage["source"]},
        ]
    return [
        {
            "role": "system",
            "content": (
                f"Write exactly one concise summary sentence in {language}, "
                "the same language as the source. State the main event or decision. "
                "Use only facts stated in the passage, "
                "preserving names, places, and numbers. "
                "Return only the summary sentence."
            ),
        },
        {"role": "user", "content": passage["source"]},
    ]


def transformers_runner(*, sample: bool):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig

    torch.set_num_threads(min(4, torch.get_num_threads()))
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, revision=REVISION, use_safetensors=True, dtype=torch.float32,
    ).eval()
    settings = {"temperature": 0.6, "top_k": 20, "top_p": 0.95} if sample else {}
    configuration = GenerationConfig(
        max_new_tokens=64,
        do_sample=sample,
        eos_token_id=model.generation_config.eos_token_id,
        pad_token_id=tokenizer.pad_token_id,
        **settings,
    )

    def generate(messages: list[dict[str, str]]) -> str:
        encoded = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True, enable_thinking=False,
            return_dict=True, return_tensors="pt",
        )
        with torch.inference_mode():
            output = model.generate(
                **encoded, generation_config=configuration, use_model_defaults=False,
            )
        generated = output[0, encoded["input_ids"].shape[-1]:]
        return tokenizer.decode(generated, skip_special_tokens=True).strip()

    return generate


def llama_cpp_runner(port: int):
    def generate(messages: list[dict[str, str]]) -> str:
        payload = {
            "messages": messages,
            "max_tokens": 96,
            "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        request = Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=100) as response:
            result = json.load(response)
        return result["choices"][0]["message"]["content"].strip()

    return generate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--llama-port", type=int)
    parser.add_argument("--model", default=GGUF_MODEL)
    parser.add_argument("--revision", default=GGUF_REVISION)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--pashto-prompt", action="store_true")
    parser.add_argument("--language")
    options = parser.parse_args()
    if options.llama_port and options.sample:
        parser.error("The llama.cpp comparison uses greedy decoding.")
    started = perf_counter()
    if options.llama_port:
        generate = llama_cpp_runner(options.llama_port)
        model, revision, load_seconds = options.model, options.revision, None
    else:
        generate = transformers_runner(sample=options.sample)
        model, revision = MODEL, REVISION
        load_seconds = round(perf_counter() - started, 3)

    passages = json.loads(options.corpus.read_text(encoding="utf-8"))
    if options.language:
        passages = [
            passage for passage in passages if passage["language"] == options.language
        ]
    results = []
    for passage in passages:
        start = perf_counter()
        summary = generate(messages_for(passage, pashto_prompt=options.pashto_prompt))
        elapsed = perf_counter() - start
        results.append({
            "id": passage["id"], "summary": summary, "seconds": round(elapsed, 4),
        })
        print(f"Completed {passage['id']}", file=sys.stderr, flush=True)
    print(json.dumps({
        "model": model,
        "revision": revision,
        "decoding": "sampling" if options.sample else "greedy",
        "model_load_seconds": load_seconds,
        "pashto_prompt": options.pashto_prompt,
        "outputs": results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
