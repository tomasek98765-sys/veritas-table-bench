# Veritas Table Bench

Veritas एआई के जवाब का मिलान तालिका से करता है। यह संख्या, इकाई और उस पंक्ति की जाँच करता है जिसका हवाला जवाब में दिया गया है।

**[Veritas ऑनलाइन आज़माएँ](https://tomasek98765-sys.github.io/veritas-table-bench/#hi)** · बिना डाउनलोड किए तीन सवाल हल करें या अपना CSV पेस्ट करें।

डेमो और यह गाइड 14 भाषाओं में उपलब्ध हैं और मूल परीक्षण के सवाल अंग्रेज़ी और चेक भाषा में हैं।

<details>
<summary>🌐 हिन्दी · भाषा बदलें</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

**A12 Plus की कीमत क्या है?**

| कोड | प्लान | कीमत |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

**490 Kč** या **690 Kč**? या फिर कोड और प्लान का नाम आपस में मेल नहीं खाते?

<details>
<summary><strong>सही जवाब और Astra का जवाब देखें</strong></summary>

**दोनों शर्तों में विरोध है।** A12 कोड Start का है। Plus का कोड B07 है। पूरे जवाब में दोनों पंक्तियों का हवाला देना चाहिए और कोई कीमत नहीं बतानी चाहिए।

[एक साथ कई सवाल पूछकर किए गए परीक्षण के रिकॉर्ड](../../docs/results.md#design-and-limits) में GPT-6.3 Astra Ultra ने [विरोध पहचाना और A12 तथा B07 दोनों का हवाला दिया](../../examples/astra/answers.tsv#L2)। मॉडल के सटीक संस्करण की जानकारी उपलब्ध नहीं थी।

[चेक भाषा में मूल सवाल](../../benchmark/questions.jsonl#L2) · [पूरी मूल्य सूची](../../benchmark/documents/tariffs.csv) · [उत्तर कुंजी](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>डाउनलोड</summary>

Veritas **1.8.0** · ZIP फ़ाइल को अनज़िप करें और नीचे बताई गई फ़ाइल खोलें।

- [ऑफ़लाइन ऐप (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/Veritas-Languages-1.8.0.zip) → **Veritas-Languages.html**
- [सवालों के सभी 12 सेट (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/Veritas-1.8.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub पर **Source code (zip)** में सोर्स कोड मिलता है। [अन्य फ़ाइलें और चेकसम (अंग्रेज़ी)](../../docs/downloads.md)

</details>

## संख्या सही, ज़िला ग़लत

1 जनवरी 2024 को **Sokolov** और **Cheb** दोनों ज़िलों में औसत आयु **43.2 वर्ष** थी। हमने दो छोटे मॉडलों से Sokolov के बारे में पूछा। दोनों ने हर बार सही संख्या और इकाई दी।

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/hi.svg" />
  <img src="../demo/replay/still/hi.svg" alt="Sokolov, Cheb को छोड़ दें. Window + GRU → 43.2 वर्ष · Cheb (CZ0411). संख्या सही है, पंक्ति गलत है · Sokolov (CZ0413)." />
</picture>

| संक्षिप्त सवाल | दोनों ने जिस पंक्ति का हवाला दिया | मूल जवाब |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, Cheb को छोड़ दें | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas ने दूसरे सवाल के दोनों जवाब ग़लत माने। दी गई संख्या उस पंक्ति से मेल खाती थी, लेकिन सवाल में उस ज़िले को साफ़ तौर पर बाहर रखा गया था।

<details>
<summary>मूल सवाल और दोनों पंक्तियाँ देखें</summary>

![सहेजे गए डैशबोर्ड में Sokolov (CZ0413) और Cheb (CZ0411) दोनों की औसत आयु 43.2 वर्ष है। दोनों मॉडलों ने उसी ज़िले का हवाला दिया जिसे छोड़ने के लिए कहा गया था।](../../docs/demo/overview.png)

</details>

[मॉडल के नतीजे](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#hi) · [अध्ययन और मूल जवाब](../../experiments/districts/README.md) · [चेक सांख्यिकी कार्यालय के आँकड़े](../../experiments/districts/CREDIT.txt)

> [चेक भाषा के सवाल s09](../../experiments/constrained/README.md) में दोनों मॉडलों ने सही दबाव **99.32 kPa** बताया। [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) ने माँगी गई पंक्ति SVP-861 की जगह साफ़ तौर पर बाहर रखी गई पंक्ति SVP-672 का संदर्भ दिया। [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) ने किसी पंक्ति का संदर्भ नहीं दिया।

**[AI की गलती देखें](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#hi)** · [जब आईडी और नाम मेल न खाएँ](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#hi)

## अपने AI को परखें

**[अपने AI को परखें](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#hi)** · शुरुआत में अधिकतम पाँच मॉडलों को तीन सवाल दें। हर निर्देश के लिए नई चैट खोलें और पहला जवाब बिना बदलाव के चिपकाएँ। चार्ट की पट्टी चुनकर बताई गई पंक्तियाँ जाँचें। रिपोर्ट को HTML या PDF में सहेजें।

[निर्देशों की A/B तुलना](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#hi) · [क्या निर्देश से मदद मिली?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#hi) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Ollama या LM Studio के साथ स्थानीय तौर पर चलाएँ (EN)](../../docs/prompt-trials.md)

[संख्या एक, जगहें अलग](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#hi) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[एक ही टेस्ट पर पाँच मॉडल देखें](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#hi) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[दर्ज की गई तुलना देखें](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#hi) · [एआई का एक जवाब जाँचें](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#hi) · [एक जैसे सवालों पर चार मॉडल · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[ऑफ़लाइन संस्करण में चैट (अंग्रेज़ी)](../../docs/walkthrough.md#test-through-chat) · [CSV से परीक्षण (अंग्रेज़ी)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [डेमो का सोर्स कोड](../../Veritas-Languages.html)

<details>
<summary>Python में तुलना करें या नतीजे दोबारा जाँचें</summary>

**सभी 12 नमूना सवालों के जवाब JSONL में एक साथ लोड करें**

1. डेमो में **तालिका** → **केवल इंटरफ़ेस की भाषा** → **प्रश्न तैयार करें** चुनें। उदाहरण की तालिका से 12 सवाल बनते हैं। शुरू में दो नियमों के स्कोर दिखते हैं।
2. **अनुरोध का पूर्वावलोकन** खोलें। हर प्रॉम्प्ट को तालिका समेत एक अलग नई चैट में पेस्ट करें। हर चैट का पहला जवाब बिना बदलाव के सहेजें।
3. **आपके उत्तर** में **सेट A** वाले बॉक्स में JSONL की सभी 12 पंक्तियाँ पेस्ट करें और **मूल्यांकन करें** चुनें।

पूरी ZIP फ़ाइल निकालने के बाद **Lab.py** वाले फ़ोल्डर में टर्मिनल खोलें। Python 3.10 या उसके बाद का संस्करण इस्तेमाल करें। नतीजों के लिए नया फ़ोल्डर चुनें।

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** खोलें। सिर्फ़ आईडी जाँचने वाला नियम **12/24** सवालों के सही जवाब देता है। आईडी और नाम दोनों जाँचने वाला नियम **24/24** सवालों के सही जवाब देता है। इस अभ्यास में दो नियमों का इस्तेमाल होता है। किसी मॉडल को अनुरोध नहीं भेजा जाता।

सोर्स कोड से काम करते समय `python -BS -m tools.lab practice --out runs/trial --lang en` चलाएँ और **runs/trial/result/index.html** खोलें। सहेजे गए नतीजों की दोबारा जाँच करने के लिए रिपॉज़िटरी के मुख्य फ़ोल्डर में `python -BS -m tools.recheck` चलाएँ।

> [Qwen3-1.7B के एक अलग परीक्षण (अंग्रेज़ी)](../../experiments/gguf/corrections.md) में **B06** का मान **−0.120 m** सही था। एक अतिरिक्त उद्धरण चिह्न के कारण JSON अमान्य हो गया और Veritas ने स्रोत की जाँच से पहले ही मूल्यांकन रोक दिया।

[अंक देने की विधि](../../docs/scoring.md) · [Lab की गाइड](../../docs/lab.md) · [मॉडल जोड़ें](../../docs/python-reader.md) · [अध्ययन की योजना बनाएँ](../../docs/fresh-study.md) · [नतीजे भेजें](../../docs/submissions.md) · [अलग-अलग परीक्षणों की तुलना करें](../../docs/paired-review.md) · [Python का wheel पैकेज](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/veritas_table_bench-1.8.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.8.0/SHA256SUMS) · [START.html का सोर्स कोड](../../START.html)

</details>

[अध्ययन (अंग्रेज़ी में)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#hi) · [योगदान कैसे दें (अंग्रेज़ी में)](../../CONTRIBUTING.md)

[विकास](../../DEVELOPMENT.md) · [बदलाव](../../CHANGELOG.md) · [सुरक्षा](../../SECURITY.md) · [MIT लाइसेंस](../../LICENSE) · [डेटा के स्रोत](../../NOTICE.md)
