# Veritas Table Bench

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · **हिन्दी** · [বাংলা](bn.md) · [Bahasa Indonesia](id.md) · [العربية](ar.md) · [اردو](ur.md)

[अध्ययन (अंग्रेज़ी में)](../../docs/research.md) · [योगदान कैसे दें (अंग्रेज़ी में)](../../CONTRIBUTING.md)

**Veritas एआई के जवाब का मिलान तालिका से करता है। यह संख्या, इकाई और उस पंक्ति की जाँच करता है जिसका हवाला जवाब में दिया गया है।** अंग्रेज़ी और चेक भाषा के परीक्षणों में ऐसे सवाल भी हैं जिनमें जानकारी अधूरी है या शर्तें आपस में टकराती हैं।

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

**[Veritas को 14 भाषाओं में आज़माएँ (छोटी ZIP फ़ाइल)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip)** · [अलग HTML फ़ाइल](../../Veritas-Languages.html)

ZIP फ़ाइल निकालें और ब्राउज़र में **Veritas-Languages.html** खोलें। ऐप ब्राउज़र की प्राथमिकताओं के अनुसार भाषा चुनता है। ऊपर दिए गए मेन्यू से आप भाषा बदल सकते हैं। तीन सवाल हल करके देखें या अपनी CSV तालिका पेस्ट करें। इसके लिए इंटरनेट की ज़रूरत नहीं है।

<details>
<summary>डाउनलोड · Veritas 1.1.0</summary>

**1.1.0** · **[पूरी ZIP फ़ाइल डाउनलोड करें](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip)** · [मूल HTML डैशबोर्ड](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.html) · [Python का wheel पैकेज](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

**Veritas-1.1.0.zip** की फ़ाइलें निकालें। अंग्रेज़ी के लिए **index.html** और चेक भाषा के लिए **index.cs.html** खोलें। कई भाषाओं वाला ऐप **languages/** फ़ोल्डर में है। पूरी ZIP में सवालों के सभी 12 सेट हैं। GitHub पर **Source code (zip)** में सोर्स कोड मिलता है।

[फ़ाइल कैसे चुनें (अंग्रेज़ी में)](../../docs/compatibility.md) · [फ़ाइलों की जाँच (अंग्रेज़ी में)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## संख्या सही, ज़िला ग़लत

हमने दो छोटे मॉडलों, Window और GRU, से **Sokolov** ज़िले के निवासियों की औसत आयु पूछी। दोनों ने सही ज़िले की पंक्ति का हवाला दिया। जब हमने सवाल में “Cheb को छोड़ दें” जोड़ा, तो दोनों ने **Cheb** का ही हवाला दिया।

1 जनवरी 2024 को दोनों ज़िलों की औसत आयु **43.2 वर्ष** थी। अगर हम सिर्फ़ यह जाँचें कि जवाब में दी गई संख्या उस पंक्ति में है या नहीं, तो यह ग़लती पकड़ में नहीं आएगी।

<details>
<summary>मूल सवाल और दोनों पंक्तियाँ देखें</summary>

![सहेजे गए डैशबोर्ड में Sokolov (CZ0413) और Cheb (CZ0411) दोनों की औसत आयु 43.2 वर्ष है। दोनों मॉडलों ने उसी ज़िले का हवाला दिया जिसे छोड़ने के लिए कहा गया था।](../../docs/demo/overview.png)

</details>

[अध्ययन और मूल जवाब](../../experiments/districts/README.md) · [चेक सांख्यिकी कार्यालय के आँकड़े](../../experiments/districts/CREDIT.txt)

## खुद आज़माएँ

GitHub पर HTML फ़ाइल के लिए **Download raw file** चुनें और सहेजी गई फ़ाइल ब्राउज़र में खोलें। कुछ भी इंस्टॉल करने या खाता बनाने की ज़रूरत नहीं है। नीचे दिए गए मूल उदाहरण अंग्रेज़ी और चेक भाषा में हैं।

- [तीन सवाल हल करें](../../docs/demo/FirstSteps.html) और हर जवाब की तुरंत जाँच करें।
- [START.html](../../START.html) से [चैट में अपने एआई को परखें](../../docs/walkthrough.md#test-through-chat)। नई चैट में सिर्फ़ प्रॉम्प्ट कॉपी करें और जवाब वापस Veritas में पेस्ट करें। HTML फ़ाइल में सही जवाब भी हैं।
- [अपनी तालिका का इस्तेमाल करने के लिए](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) **START.html** में **Build from CSV** चुनें।

<details>
<summary>Python में तुलना करें या नतीजे दोबारा जाँचें</summary>

पूरी ZIP फ़ाइल निकालने के बाद **Lab.py** वाले फ़ोल्डर में टर्मिनल खोलें। Python 3.10 या उसके बाद का संस्करण इस्तेमाल करें। नतीजों के लिए नया फ़ोल्डर चुनें।

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

**trial/result/index.html** खोलें। सिर्फ़ आईडी जाँचने वाला नियम **12/24** सवालों के सही जवाब देता है। आईडी और नाम दोनों जाँचने वाला नियम **24/24** सवालों के सही जवाब देता है। इस अभ्यास में दो नियमों का इस्तेमाल होता है। किसी मॉडल को अनुरोध नहीं भेजा जाता।

सोर्स कोड से काम करते समय `python -BS -m tools.lab practice --out runs/trial --lang en` चलाएँ और **runs/trial/result/index.html** खोलें। सहेजे गए नतीजों की दोबारा जाँच करने के लिए रिपॉज़िटरी के मुख्य फ़ोल्डर में `python -BS -m tools.recheck` चलाएँ।

[अंक देने की विधि](../../docs/scoring.md) · [Lab की गाइड](../../docs/lab.md) · [मॉडल जोड़ें](../../docs/python-reader.md) · [अध्ययन की योजना बनाएँ](../../docs/fresh-study.md) · [नतीजे भेजें](../../docs/submissions.md) · [अलग-अलग परीक्षणों की तुलना करें](../../docs/paired-review.md)

</details>

[विकास](../../DEVELOPMENT.md) · [बदलाव](../../CHANGELOG.md) · [सुरक्षा](../../SECURITY.md) · [MIT लाइसेंस](../../LICENSE) · [डेटा के स्रोत](../../NOTICE.md)
