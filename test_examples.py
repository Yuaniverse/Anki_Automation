import sys
import os

sys.path.append(os.path.dirname(__file__))
from add_to_anki import format_to_anki

examples = [
"""grommet, 名詞, 護孔接圈、金屬孔眼。通常是指鑲嵌在布料、皮革或板材孔洞邊緣的環狀零件，用來保護孔洞不被撕裂，或讓繩索、電線順利穿過而不被磨損。

**同義詞:**
名詞: eyelet, ring, washer

**例句：**

1. The canvas cover has metal grommets along the edges for the rope to pass through.
（這塊帆布蓋邊緣有金屬護孔接圈，可以讓繩索穿過。）
**記憶錨點：** 想像帆布鞋上穿鞋帶的小圓金屬圈。
2. We used a rubber grommet to protect the wires from the sharp edges of the metal box.
（我們使用橡膠墊圈來保護電線，避免被金屬盒的銳利邊緣割傷。）
**記憶錨點：** 想像保護電線的橡膠「小救生圈」。

**常見用法：**

* **Rubber grommet** (橡膠墊圈)
* **Metal grommet** (金屬孔眼)

---

想試試看用 **grommet** 練習造句，或是需要針對其他單字進行詳細解析嗎？""",

"""illustration, 名詞 (n.), 插圖、圖解、實例說明。指用來解釋、裝飾或澄清文字內容的圖片、圖表或例子。

### 同義詞:

**n.**: picture, diagram, drawing, example, demonstration

---

### 例句：

1. The textbook contains a clear **illustration** of the human heart.
（這本教科書包含了一張清晰的人體心臟**圖解**。）
**記憶錨點**：想像翻開生物課本，看到一張標示各部位名稱的彩色構造圖。
2. This story serves as a perfect **illustration** of the importance of teamwork.
（這個故事是團隊合作重要性的絕佳**例證**。）
**記憶錨點**：想像在一場演講中，講者講了一個小故事來「照亮」他想表達的道理。

---

### 常見搭配詞：

1. **For illustration only** (僅供示意)
2. **Technical illustration** (技術圖解)
3. **A vivid illustration** (生動的例證/說明)

---

**需要我幫你把這個單字放入 Email 潤飾（+）中，或是進行更多的翻譯練習（!）嗎？**""",

"""delicate, 形容詞, 精細的；脆弱的；敏感的；棘手的。用來形容東西很容易壞、很細緻，或事情需要小心處理。

同義詞:

形容詞: fragile, sensitive
形容詞: fine, gentle

例句：

This glass is very delicate, so handle it carefully.
（這個玻璃很脆弱，所以要小心拿。）
記憶錨點：想像一個很薄的水晶杯，一不小心就會打破。

She has delicate skin that burns easily in the sun.
（她的皮膚很敏感，很容易被曬傷。）
記憶錨點：想像皮膚像薄薄的紙，被太陽一曬就變紅。

常見搭配詞組合：

delicate skin（敏感肌膚）
delicate balance（微妙的平衡）
delicate issue（棘手／敏感的問題）""",

"""cholesterol, 名詞 (Noun), 膽固醇。一種存在於人體血液與細胞中的脂肪類物質，是製造細胞膜與荷爾蒙的重要原料，但過高會增加心血管疾病風險。

---

**同義詞:**

* **Noun:** blood fat, lipid

---

**例句：**

1. High **cholesterol** levels can increase the risk of heart disease.
（高**膽固醇**水平會增加患心臟病的風險。）

> **記憶錨點：** 想像血管像水管，膽固醇就像黏在管壁上的黃色油脂，讓水流（血液）變慢。

2. Avocado contains healthy fats that help manage your **cholesterol**.
（酪梨含有健康的脂肪，有助於管理你的**膽固醇**。）

> **記憶錨點：** 想像一顆綠色的酪梨變成一面小盾牌，幫你擋住不好的膽固醇。

---

**常見搭配詞組合：**

* **High/Low cholesterol** (高/低膽固醇)
* **Cholesterol level** (膽固醇水平)
* **Lower your cholesterol** (降低你的膽固醇)

---

請問還有其他單字需要我為您解析，或是需要進行其他的翻譯、造句練習嗎？"""
]

with open("out.txt", "w", encoding="utf-8") as f:
    for i, text in enumerate(examples):
        print(f"=== Example {i+1} ===")
        word, front, back = format_to_anki(text)
        print("FRONT:")
        f.write(front + "\n")
        f.write("BACK:\n")
        f.write(back + "\n")
        f.write("\n" + "="*40 + "\n\n")
