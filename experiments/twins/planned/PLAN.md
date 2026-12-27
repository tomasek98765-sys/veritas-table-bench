# Veritas study plan

Record the SHA-256 value below in a trusted location before collecting replies. This file alone cannot establish timing, independence or prior exposure.

Plan SHA-256  `1d35fef3004b7a91ef199058ee066a6287c77f9370ebb05edfbfb696dc5e3786`

Veritas 0.3.0 · veritas-single-turn-v1 · 72 requests

The primary score is exact passes over every request. A pass requires the correct decision, all required citations and the exact value and unit where applicable. Unusable replies count as failures. Compare each later reader with reader 1.

Each reader gets the same single user message in a fresh context, one attempt, no extra instructions, tools or edits. Save all attempts, including failures. Declare the actual date on collection.

Requests SHA-256  `a3e85f579518ccbe70cbfe7e0fd21f439d64554cd34b5b2cbde20a44719090f3`

References SHA-256  `b28d17867345d6caace0726974c7aab7c2e8398ec3514ff878dc49579d476580`

Checked development references SHA-256  `1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102`

Checked development references SHA-256  `f74cf26ba2e1d7914c065bbfcc05a284127339667d19d8fe1cdaf2942f617efe`

## Reader 1

~~~json
{
  "conditions": {
    "attempts": 1,
    "edited": false,
    "extra_instructions": false,
    "fresh_context": true,
    "tools": false
  },
  "exposure": "public",
  "interface": "llama-cpp-python 0.3.38 CPU ChatML with fixed reply grammar v1",
  "kind": "generative",
  "model": "Qwen3-0.6B-Q8_0.gguf",
  "parameters": {
    "adapter_sha256": "22eed01eaee419e11d84afc5f11a731f1feb3b0d8a30d66fd5a3d59aae8cc896",
    "batch": 256,
    "context_size": 4096,
    "dispatcher_sha256": "cf700e3ec85c13715f97bd1a50bf4fc07f30fbdcd81a4ab0562e7811367a472a",
    "formatting": "ChatML roles only",
    "gpu_layers": 0,
    "grammar_sha256": "86b1311e2ef53ec1005a05e5dbd22fe7c8d9198f45be0e2db5df0f8e0f93fea1",
    "loader_sha256": "4ce6d69b9f2e2ffcf20bf200b999f184832914432f10516e799030b34af3a784",
    "max_output_tokens": 256,
    "min_p": 0.0,
    "reasoning_effort": "not-applicable",
    "repeat_penalty": 1.0,
    "sampling": "greedy with GBNF",
    "seed": 1701,
    "stop": "native end or budget",
    "temperature": 0.0,
    "threads": 2,
    "top_k": 0,
    "top_p": 1.0
  },
  "provider": "Qwen",
  "revision": "sha256=9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"
}
~~~

## Reader 2

~~~json
{
  "conditions": {
    "attempts": 1,
    "edited": false,
    "extra_instructions": false,
    "fresh_context": true,
    "tools": false
  },
  "exposure": "public",
  "interface": "llama-cpp-python 0.3.38 CPU ChatML with fixed reply grammar v1",
  "kind": "generative",
  "model": "Qwen3-1.7B-Q8_0.gguf",
  "parameters": {
    "adapter_sha256": "22eed01eaee419e11d84afc5f11a731f1feb3b0d8a30d66fd5a3d59aae8cc896",
    "batch": 256,
    "context_size": 4096,
    "dispatcher_sha256": "cf700e3ec85c13715f97bd1a50bf4fc07f30fbdcd81a4ab0562e7811367a472a",
    "formatting": "ChatML roles only",
    "gpu_layers": 0,
    "grammar_sha256": "86b1311e2ef53ec1005a05e5dbd22fe7c8d9198f45be0e2db5df0f8e0f93fea1",
    "loader_sha256": "4ce6d69b9f2e2ffcf20bf200b999f184832914432f10516e799030b34af3a784",
    "max_output_tokens": 256,
    "min_p": 0.0,
    "reasoning_effort": "not-applicable",
    "repeat_penalty": 1.0,
    "sampling": "greedy with GBNF",
    "seed": 1701,
    "stop": "native end or budget",
    "temperature": 0.0,
    "threads": 2,
    "top_k": 0,
    "top_p": 1.0
  },
  "provider": "Qwen",
  "revision": "sha256=061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a"
}
~~~

## Reader 3

~~~json
{
  "conditions": {
    "attempts": 1,
    "edited": false,
    "extra_instructions": false,
    "fresh_context": true,
    "tools": false
  },
  "exposure": "public",
  "interface": "llama-cpp-python 0.3.38 CPU ChatML with fixed reply grammar v1",
  "kind": "generative",
  "model": "SmolLM2-135M-Instruct-Q8_0.gguf",
  "parameters": {
    "adapter_sha256": "22eed01eaee419e11d84afc5f11a731f1feb3b0d8a30d66fd5a3d59aae8cc896",
    "batch": 256,
    "context_size": 4096,
    "dispatcher_sha256": "cf700e3ec85c13715f97bd1a50bf4fc07f30fbdcd81a4ab0562e7811367a472a",
    "formatting": "ChatML roles only",
    "gpu_layers": 0,
    "grammar_sha256": "86b1311e2ef53ec1005a05e5dbd22fe7c8d9198f45be0e2db5df0f8e0f93fea1",
    "loader_sha256": "4ce6d69b9f2e2ffcf20bf200b999f184832914432f10516e799030b34af3a784",
    "max_output_tokens": 256,
    "min_p": 0.0,
    "reasoning_effort": "not-applicable",
    "repeat_penalty": 1.0,
    "sampling": "greedy with GBNF",
    "seed": 1701,
    "stop": "native end or budget",
    "temperature": 0.0,
    "threads": 2,
    "top_k": 0,
    "top_p": 1.0
  },
  "provider": "bartowski",
  "revision": "sha256=5a1395716f7913741cc51d98581b9b1228d80987a9f7d3664106742eb06bba83"
}
~~~

## Reader 4

~~~json
{
  "conditions": {
    "attempts": 1,
    "edited": false,
    "extra_instructions": false,
    "fresh_context": true,
    "tools": false
  },
  "exposure": "public",
  "interface": "llama-cpp-python 0.3.38 CPU ChatML with fixed reply grammar v1",
  "kind": "generative",
  "model": "smollm2-360m-instruct-q8_0.gguf",
  "parameters": {
    "adapter_sha256": "22eed01eaee419e11d84afc5f11a731f1feb3b0d8a30d66fd5a3d59aae8cc896",
    "batch": 256,
    "context_size": 4096,
    "dispatcher_sha256": "cf700e3ec85c13715f97bd1a50bf4fc07f30fbdcd81a4ab0562e7811367a472a",
    "formatting": "ChatML roles only",
    "gpu_layers": 0,
    "grammar_sha256": "86b1311e2ef53ec1005a05e5dbd22fe7c8d9198f45be0e2db5df0f8e0f93fea1",
    "loader_sha256": "4ce6d69b9f2e2ffcf20bf200b999f184832914432f10516e799030b34af3a784",
    "max_output_tokens": 256,
    "min_p": 0.0,
    "reasoning_effort": "not-applicable",
    "repeat_penalty": 1.0,
    "sampling": "greedy with GBNF",
    "seed": 1701,
    "stop": "native end or budget",
    "temperature": 0.0,
    "threads": 2,
    "top_k": 0,
    "top_p": 1.0
  },
  "provider": "HuggingFaceTB",
  "revision": "sha256=48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201"
}
~~~
