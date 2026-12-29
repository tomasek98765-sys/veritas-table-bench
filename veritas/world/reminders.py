"""Editable candidate instructions. The only substitution is the public question ID."""
from . import LANGUAGES

REMINDERS = {
    "cs": "Do pole id zkopíruj přesně „{qid}“. Do citations patří pouze ID z rows. Vyhledej kód a celý název zvlášť. Pokud jeden chybí, vrať unknown. Pokud ukazují na různé řádky, vrať conflict a cituj oba.",
    "de": "Kopiere „{qid}“ genau in id. In citations gehören nur IDs aus rows. Suche Code und vollständigen Namen getrennt. Fehlt einer, antworte mit unknown. Verweisen sie auf verschiedene Zeilen, antworte mit conflict und belege beide.",
    "en": "Copy “{qid}” exactly into id. Only IDs from rows belong in citations. Look up the code and the full label separately. If either is missing, return unknown. If they point to different rows, return conflict and cite both.",
    "es": "Copia «{qid}» exactamente en id. En citations usa solo ID de rows. Busca el código y el nombre completo por separado. Si falta uno, devuelve unknown. Si apuntan a filas distintas, devuelve conflict y cita ambas.",
    "fr": "Copie exactement « {qid} » dans id. Dans citations, utilise uniquement les identifiants de rows. Cherche séparément le code et le nom complet. Si l’un manque, renvoie unknown. S’ils désignent des lignes différentes, renvoie conflict et cite les deux.",
    "pt": "Copie exatamente “{qid}” em id. Em citations, use apenas IDs de rows. Procure o código e o nome completo separadamente. Se um deles faltar, retorne unknown. Se indicarem linhas diferentes, retorne conflict e cite as duas.",
    "ru": "Скопируй «{qid}» без изменений в id. В citations указывай только идентификаторы из rows. Найди код и полное название по отдельности. Если что-то отсутствует, верни unknown. Если они указывают на разные строки, верни conflict и укажи обе строки.",
    "zh": "将“{qid}”原样复制到 id。citations 只填 rows 中的行 ID。分别查找代码和完整名称。若有一项缺失，返回 unknown。若指向不同的行，返回 conflict 并引用这两行。",
    "ja": "「{qid}」をそのまま id にコピーしてください。citations には rows の行 ID だけを入れます。コードと正式名称を別々に検索し、どちらかが見つからなければ unknown を返してください。異なる行を指す場合は conflict を返し、両方の行を引用してください。",
    "hi": "id में “{qid}” को हूबहू लिखें। citations में केवल rows की पंक्तियों के आईडी दें। कोड और पूरा नाम अलग-अलग खोजें। कोई एक न मिले तो unknown दें। अगर वे अलग पंक्तियों को दर्शाते हैं तो conflict दें और दोनों पंक्तियों का हवाला दें।",
    "bn": "id-তে “{qid}” হুবহু লিখুন। citations-এ কেবল rows থেকে সারির আইডি দিন। কোড ও সম্পূর্ণ নাম আলাদাভাবে খুঁজুন। যেকোনো একটি না পেলে unknown দিন। ভিন্ন সারি নির্দেশ করলে conflict দিন এবং দুটি সারিই উল্লেখ করুন।",
    "id": "Salin “{qid}” persis ke id. Dalam citations, gunakan hanya ID dari rows. Cari kode dan nama lengkap secara terpisah. Jika salah satunya tidak ada, kembalikan unknown. Jika keduanya menunjuk baris berbeda, kembalikan conflict dan rujuk kedua baris.",
    "ar": "انسخ «{qid}» كما هو في id. ضع في citations معرّفات الصفوف من rows فقط. ابحث عن الرمز والاسم الكامل كلًّا على حدة. إذا غاب أحدهما فأرجع unknown. وإذا أشارا إلى صفين مختلفين فأرجع conflict واستشهد بكليهما.",
    "ur": "id میں «{qid}» بالکل اسی طرح نقل کریں۔ citations میں صرف rows کی قطاروں کے شناختی نمبر دیں۔ کوڈ اور پورا نام الگ الگ تلاش کریں۔ اگر کوئی ایک نہ ملے تو unknown دیں۔ اگر دونوں مختلف قطاروں کی طرف اشارہ کریں تو conflict دیں اور دونوں کے حوالے دیں۔",
}

if tuple(REMINDERS) != LANGUAGES or any(s.count("{qid}") != 1 for s in REMINDERS.values()):
    raise ValueError("incomplete prompt reminders")
