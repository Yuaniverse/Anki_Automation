import sys
import os
import json

sys.path.append(os.path.dirname(__file__))
from add_to_anki import parse_card_json, render_front, render_back

# 以「LLM 已輸出的 JSON」為輸入,驗證套版結果。結果寫入 out.txt 供人工核對。
examples = [
r"""```json
{
  "word": "downfall",
  "pos": "名詞",
  "definition": "衰敗、垮台、毀滅。指一個人、組織、國家或政權從強盛走向滅亡、失敗或失去權力的過程;也可以指暴雨、暴雪。",
  "synonyms": [
    { "pos": "名詞", "words": ["ruin", "collapse", "failure", "destruction", "overthrow"] }
  ],
  "examples": [
    {
      "en": "Greed was the main cause of the king's downfall.",
      "zh": "貪婪是國王垮台的主要原因。",
      "mnemonic": "想像一個國王雙手抱著滿滿的金幣,卻因為太重而從高高的王座上重重摔下來的畫面。"
    },
    {
      "en": "The company's refusal to adapt to new technology led to its downfall.",
      "zh": "這家公司拒絕順應新技術,最終導致了它的衰敗。",
      "mnemonic": "在智慧型手機興起的時代,一家堅持只做傳統按鍵手機的大工廠,最後落得關門大吉、雜草叢生的荒涼景象。"
    }
  ],
  "collocations": [
    { "phrase": "bring about someone's downfall", "meaning": "導致某人垮台" },
    { "phrase": "cause of the downfall", "meaning": "衰敗的原因" },
    { "phrase": "sudden downfall", "meaning": "突然的崩潰" }
  ]
}
```""",
    json.dumps({
        "word": "Venture",
        "pos": "名詞、動詞",
        "definition": "冒險、冒險事業;冒險進行。",
        "synonyms": [
            {"pos": "名詞", "words": ["Enterprise", "Undertaking"]},
            {"pos": "動詞", "words": ["Risk", "Dare"]},
        ],
        "examples": [
            {"en": "Starting a new business is always a risky venture.",
             "zh": "創立新事業總是一項充滿風險的冒險事業。", "mnemonic": ""},
        ],
        "collocations": [{"phrase": "venture capital", "zh": "風險投資"}],
    }, ensure_ascii=False),
]

with open("out.txt", "w", encoding="utf-8") as f:
    for i, text in enumerate(examples, 1):
        data = parse_card_json(text)
        word, front = render_front(data)
        back = render_back(data)
        f.write(f"=== Example {i} (word={word}) ===\n")
        f.write("FRONT:\n" + front + "\n")
        f.write("BACK:\n" + back + "\n")
        f.write("\n" + "=" * 40 + "\n\n")
        print(f"Example {i}: OK ({word})")

print("已寫入 out.txt")
