# Fitted readers and training recipe

The two small conditional language models generate a token sequence conditioned on a table request. Both are task-specific and learn from scratch. They have no general pretraining or provider API. Neither uses the repository's mention classifiers. The code here is research material outside the installable Veritas package.

| Reader in plan order | Decoder | Trainable scalars | SHA-256 of the complete archive |
|---|---|---:|---|
| Window | Last six generated lexical tokens, feed-forward tanh | 18,105 | `d176f5016fdd9942512fead6e913310c273626799ee36b618db2bb7bb0482b41` |
| GRU | Gated recurrent unit over the prefix | 25,881 | `eded2159b55bbb9543ab2d629e1898f79d6d8ebe10a91654b3684ff0cc316864` |

## What the networks learn

[model.py](model.py) receives the complete single-turn prompt. It expects the public JSON on the final nonempty line. It uses hashed words from the instruction and question text. For every row it computes features for literal ID and label matches, partial word overlap, nested spans, position, sentence boundaries, punctuation and nearby words. These features intentionally give both systems a table-specific inductive bias. Every row remains eligible, including an excluded row or one with no lexical overlap. Cell values and units remain available as strings. The models cannot infer a new decimal by arithmetic.

A learned encoder maps each of the 120 features per row to 32 hidden units and 16 key coordinates. Summed row vectors and 64 text features condition the decoder via a 32-unit layer. Both decoders have 48 hidden units and 16-dimensional token embeddings. Each predicts the next lexical token given this input and its own previous output. The GRU carries a state over the full prefix. Window uses a feed-forward layer on the six preceding embeddings. Both have the same six-token feature for recently copied rows. Its coefficients are learned. It never forbids repetitions.

The vocabulary consists of JSON punctuation, complete JSON string tokens seen as keys or statuses in development, `null`, end of sequence, the current request ID and every quoted cell. The request ID uses one slot regardless of its spelling. For every step a shared softmax covers the fixed tokens and attention scores for copying each of the four fields from any row. Sum the probability of every way to spell a token, including copies from several cells. During generation emit the token of maximum total probability. Break ties by first occurrence in the vocabulary. Stop on end of sequence or after 64 tokens. Concatenate the emitted token strings verbatim. No code decides which status, punctuation, cells or ID to put in an answer. The vocabulary is limited to this response language. Missing punctuation, duplicate citations, incorrect copies and other failures are possible.

## Refit

From the checkout root use CPython 3.12.14 and NumPy 2.3.5 on Linux x86-64. No other ML library is required. Use a fresh output directory. Pre-existing downloaded weights are unnecessary.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m experiments.signal48.train --out runs/refit
python -B -m unittest experiments.signal48.test_models -v
~~~

[train.py](train.py) checks both development digests before fitting. It uses the 500 public prompt strings and serializes their responses in a consistent key order with the public request ID. Citation order follows the recorded development targets. The objective is the average negative log probability of the true next surface token under teacher forcing. A correct token may correspond to several source pointers. Only training padding is masked. Each model has 40 epochs with 20 batches of 25 cases. Both use Adam with learning rate 0.006, beta values 0.9 and 0.999, epsilon 1e-8, initialization seed 19037 and shuffle seed 5861. No validation selection among epochs.

The [record](weights/training.json) includes mean batch losses for all epochs. Two complete fits in the original environment gave identical archives. These are binary NumPy arrays loaded with `allow_pickle=False`. Small floating-point changes across BLAS implementations, architectures or versions can change retrained weights. Use the original archives when auditing the original run.

As a **training-set diagnostic** only, decoding all 500 training prompts produced 497 exact passes for Window and 493 for GRU. Two and four responses respectively were invalid. The remaining one and three errors involved citation sets. These counts provide no evidence on new input. Numerical checks covered all 24 parameter tensors. Tests also exercise causal decoding, repeated cell probabilities, generation without syntax repairs, fresh contexts and weight validation.
