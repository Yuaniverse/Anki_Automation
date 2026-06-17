import pyperclip
import requests
import html
import json
import re
import asyncio
import base64
import os
import tempfile

# ===================================================================
# 新版流程:LLM 已輸出結構化 JSON,本程式只負責「驗證 → 套版 → 匯入」
# JSON schema(見 prompt 範本):
# {
#   "word": str,
#   "pos": str,
#   "definition": str,
#   "synonyms":   [{ "pos": str, "words": [str, ...] }, ...],
#   "examples":   [{ "en": str, "zh": str, "mnemonic": str }, ...],
#   "collocations":[{ "phrase": str, "meaning": str }, ...]
# }
# ===================================================================

def get_clipboard_text() -> str:
    """從剪貼簿取得文字"""
    return pyperclip.paste()

def esc(s) -> str:
    """轉義 HTML 特殊字元(<, >, &);非字串一律轉成字串"""
    return html.escape(str(s if s is not None else ""), quote=False)

def parse_card_json(raw: str) -> dict:
    """
    容錯解析剪貼簿內容為卡片 dict。
    即使 LLM 多包了 ```json 程式碼框、或前後有雜訊,也能取出 JSON 本體。
    """
    if not raw or not raw.strip():
        raise ValueError("剪貼簿是空的,請先複製 LLM 輸出的 JSON。")

    text = raw.strip()
    # 去掉 ```json ... ``` 或 ``` ... ``` 程式碼框
    fence = re.match(r'^```[a-zA-Z]*\s*(.*?)\s*```$', text, flags=re.DOTALL)
    if fence:
        text = fence.group(1).strip()

    # 退一步:擷取第一個 { 到最後一個 } 之間的內容
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find('{'), text.rfind('}')
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise ValueError("無法解析為 JSON,請確認 LLM 是否依 schema 輸出。")

def render_synonyms_html(synonyms: list) -> str:
    """同義詞 → 前面 c2 內的 <ul> 區塊"""
    items = []
    for group in synonyms or []:
        pos = (group.get("pos") or "").strip()
        words = [w.strip() for w in (group.get("words") or []) if w and w.strip()]
        if not words:
            continue
        if pos:
            items.append(f"<li><b>{esc(pos)}:</b> {esc(', '.join(words))}</li>")
        else:
            items.extend(f"<li>{esc(w)}</li>" for w in words)

    if not items:
        return ""
    return "<br><br><b>同義詞:</b><br><ul>" + "".join(items) + "</ul>"

def render_front(data: dict) -> tuple:
    """回傳 (word, front_html)。front 為克漏字:c1=單字, c2=詞性+定義+同義詞"""
    word = (data.get("word") or "").strip()
    pos = (data.get("pos") or "").strip()
    definition = (data.get("definition") or "").strip()

    c2_parts = []
    if pos:
        c2_parts.append(esc(pos))
    if definition:
        c2_parts.append(esc(definition))
    c2_content = ", ".join(c2_parts) + render_synonyms_html(data.get("synonyms"))

    front = (
        '<div style="text-align: left;">'
        f"{{{{c1::{esc(word)}}}}}, {{{{c2::{c2_content}}}}}"
        "</div>"
    )
    return word, front

def render_back(data: dict) -> str:
    """回傳背面 HTML:例句(含中譯與記憶錨點)+ 常見搭配詞"""
    blocks = []

    examples = data.get("examples") or []
    if examples:
        each = []
        for i, ex in enumerate(examples, 1):
            en = (ex.get("en") or "").strip()
            zh = (ex.get("zh") or "").strip()
            mnemonic = (ex.get("mnemonic") or "").strip()
            parts = []
            if en:
                parts.append(f"{i}. {esc(en)}")
            if zh:
                parts.append(esc(zh))
            if mnemonic:
                parts.append(f"<b>記憶錨點:</b> {esc(mnemonic)}")
            if parts:
                each.append("<br>".join(parts))
        # 標題後接各例句,例句之間空一行
        blocks.append("<b>例句:</b><br>" + "<br><br>".join(each))

    collocations = data.get("collocations") or []
    if collocations:
        lines = ["<b>常見搭配詞:</b>"]
        for c in collocations:
            phrase = (c.get("phrase") or "").strip()
            # 主用 "meaning";保留 "zh" 作為容錯
            meaning = (c.get("meaning") or c.get("zh") or "").strip()
            if not phrase:
                continue
            if meaning:
                lines.append(f"&bull; {esc(phrase)} ({esc(meaning)})")
            else:
                lines.append(f"&bull; {esc(phrase)}")
        blocks.append("<br>".join(lines))

    back_html = "<br><br>".join(b for b in blocks if b)
    return f'<div style="text-align: left;">{back_html}</div>'

def generate_audio_base64(text: str) -> tuple:
    """
    生成單字發音的 Base64。優先使用 edge-tts(神經網路語音、音質佳),
    失敗(例如離線)時退回 Windows SAPI5。
    回傳 (base64_str, 副檔名)。
    """
    # --- 首選:edge-tts(輸出 mp3) ---
    try:
        import edge_tts

        temp_mp3 = os.path.join(tempfile.gettempdir(), "temp_anki_tts.mp3")

        async def _gen():
            communicate = edge_tts.Communicate(text, "en-US-AvaNeural", rate="-10%")
            await communicate.save(temp_mp3)

        asyncio.run(_gen())
        with open(temp_mp3, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        os.remove(temp_mp3)
        return encoded, "mp3"
    except Exception as e:
        print(f"edge-tts 失敗,改用 Windows SAPI5 備援:{e}")

    # --- 備援:Windows SAPI5(輸出 wav) ---
    try:
        return _generate_sapi_audio_base64(text), "wav"
    except Exception as e:
        print(f"SAPI5 也失敗,本張卡片將沒有發音:{e}")
        return "", ""

def _generate_sapi_audio_base64(text: str) -> str:
    """備援:用 Windows SAPI5(Microsoft David Desktop)生成 wav 的 Base64"""
    import subprocess

    temp_dir = tempfile.gettempdir()
    output_wav = os.path.join(temp_dir, "temp_anki_tts.wav")
    ps_path = os.path.join(temp_dir, "temp_tts_script.ps1")

    safe_text = text.replace("'", "''")
    ps_script = f"""
Add-Type -AssemblyName System.Speech
$speak = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speak.SelectVoice('Microsoft David Desktop')
$speak.Rate = -2
$speak.SetOutputToWaveFile('{output_wav}')
$speak.Speak('{safe_text}')
$speak.Dispose()
"""
    with open(ps_path, "w", encoding="utf-16") as f:
        f.write(ps_script)
    try:
        subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_path],
            check=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
        with open(output_wav, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    finally:
        for p in (ps_path, output_wav):
            if os.path.exists(p):
                os.remove(p)

def add_to_anki(deck_name: str, front: str, back: str, word: str = "") -> None:
    """使用 AnkiConnect 新增克漏字卡片(發音附在「背面額外」結尾)"""
    url = "http://127.0.0.1:8765"

    note = {
        "deckName": deck_name,
        "modelName": "克漏字",
        "fields": {
            "文字": front,
            "背面額外": back
        },
        "tags": ["自動化匯入"]
    }

    if word:
        safe_filename = word.replace(' ', '_').replace('/', '_')
        print("正在生成發音...")
        audio_b64, ext = generate_audio_base64(word)
        if audio_b64:
            note["audio"] = [{
                "data": audio_b64,
                "filename": f"tts_{safe_filename}.{ext}",
                "fields": ["背面額外"]
            }]

    payload = {"action": "addNotes", "version": 6, "params": {"notes": [note]}}

    try:
        response = requests.post(url, json=payload)
        if response.status_code != 200:
            print("無法連接到 AnkiConnect,請檢查 Anki 是否正在運行。")
            return
        result = response.json()
        if result.get("error") is None:
            print("卡片已成功新增!")
        else:
            print("新增失敗,錯誤原因:", result.get("error"))
    except Exception as e:
        print(f"發生錯誤:{str(e)}")

if __name__ == "__main__":
    try:
        deck_name = "英文"  # 請更換成您自己的牌組名稱
        raw = get_clipboard_text()
        print("原始輸入:\n", raw)

        data = parse_card_json(raw)
        word, front = render_front(data)
        back = render_back(data)

        print(f"\n解析單字: {word}")
        print("\n前面內容 (front):\n", front)
        print("\n背面內容 (back):\n", back)

        add_to_anki(deck_name, front, back, word)
    except Exception as e:
        print("執行過程中出現錯誤:", str(e))
