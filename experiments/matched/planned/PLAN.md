# Veritas study plan

Record the SHA-256 value below in a trusted location before collecting replies. This file alone cannot establish timing, independence or prior exposure.

Plan SHA-256  `a6a5bd40e639721fc00f23ea8cad1a7f4c12a90c6b1eb5b88c9fd602e7bf8739`

Veritas 0.3.0 · veritas-single-turn-v1 · 48 requests

The primary score is exact passes over every request. A pass requires the correct decision, all required citations and the exact value and unit where applicable. Unusable replies count as failures. Compare each later reader with reader 1.

Each reader gets the same single user message in a fresh context, one attempt, no extra instructions, tools or edits. Save all attempts, including failures. Declare the actual date on collection.

Requests SHA-256  `cbe48f71ebd741515529ac57f31fac64545fe819ddd0053168ca8c1985097d5f`

References SHA-256  `f74cf26ba2e1d7914c065bbfcc05a284127339667d19d8fe1cdaf2942f617efe`

Required wordings per query and language · 2

Checked development references SHA-256  `1a4fdce6b2d995b633240c7c8a4a962d703b1f0ddabd72e79fdc5aa9e18e2102`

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
  "model": "qwen2.5-0.5b-instruct-q8_0.gguf",
  "parameters": {
    "adapter_sha256": "22eed01eaee419e11d84afc5f11a731f1feb3b0d8a30d66fd5a3d59aae8cc896",
    "batch": 256,
    "context_size": 4096,
    "dispatcher_sha256": "38bd7c1a226ebbb64b8f80ea29932ef7960b687940e841d721951a595d18d4f6",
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
  "revision": "sha256=ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e"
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
  "model": "qwen2.5-1.5b-instruct-q8_0.gguf",
  "parameters": {
    "adapter_sha256": "22eed01eaee419e11d84afc5f11a731f1feb3b0d8a30d66fd5a3d59aae8cc896",
    "batch": 256,
    "context_size": 4096,
    "dispatcher_sha256": "38bd7c1a226ebbb64b8f80ea29932ef7960b687940e841d721951a595d18d4f6",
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
  "revision": "sha256=d7efb072e7724d25048a4fda0a3e10b04bdef5d06b1403a1c93bd9f1240a63c8"
}
~~~
