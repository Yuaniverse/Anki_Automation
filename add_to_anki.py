import pyperclip
import requests
import html
import re
import urllib.parse
import subprocess
import os
import tempfile
import base64

def get_clipboard_text():
    """從剪貼簿取得文字"""
    return pyperclip.paste()

def escape_html(s: str) -> str:
    """轉義HTML特殊字元，如 <, >, & 等"""
    return html.escape(s, quote=False)

def clean_markdown(text: str) -> str:
    """清理常見 Markdown 符號與多餘標註"""
    # 移除 ** (粗體)
    text = text.replace("**", "")
    # 移除 ### 或 ## 等標題符號
    text = re.sub(r'^#+\s*', '', text)
    # 移除 > (引用)
    text = re.sub(r'^>\s*', '', text)
    return text.strip()

def clean_additional_symbols(line: str) -> str:
    """
    清理多餘符號 (例如 '---')，
    並去除前後空白，方便後續判斷
    """
    line = line.replace("---", "")
    return line.strip()

def normalize_text(text: str) -> str:
    """標準化文字，移除空白並轉小寫，用於偵測關鍵字"""
    return re.sub(r'\s+', '', text.lower())

def is_section_start(line: str, keyword: str) -> bool:
    """
    檢查是否為特定段落的開始
    """
    return keyword in normalize_text(line)

def is_new_section(line: str) -> bool:
    """
    檢查是否為新區段標題
    """
    keywords = [
        "同義詞", "例句", "補充說明", "使用說明", 
        "通常使用", "通常用法", "常見用法", "常見搭配詞", "搭配詞組合"
    ]
    clean_line = clean_markdown(line)
    for kw in keywords:
        if is_section_start(clean_line, kw):
            return True
    return False

def extract_content_after_marker(line: str, marker: str) -> str:
    """
    從 line 中擷取 "marker" 後的內容
    """
    parts = re.split(rf'{marker}[:：]', line, flags=re.IGNORECASE)
    if len(parts) > 1:
        return parts[1].strip()
    return ""

def process_synonyms_fixed(text: str) -> list:
    """
    改進後的處理同義詞函式，清理多餘符號，但保留詞性標註
    """
    text = clean_markdown(text)
    if not text.strip():
        return []
        
    # 只移除開頭的列表符號，保留詞性
    text = re.sub(r'^[\*\-\•]\s*', '', text).strip()
    
    items = re.split(r'[,\n]+', text.strip())
    ans = []
    for item in items:
        # 針對每個 item 再清一次列表符號
        item = re.sub(r'^[\*\-\•]\s*', '', item).strip()
        if item:
            ans.append(item)
    return ans

def is_conversational_ending(line: str) -> bool:
    """判斷是否為 AI 常見的句尾對話"""
    keywords = ["想試試看", "需要我", "需要針對", "請問還有", "幫你把這個單字", "詳細解析嗎", "造句練習嗎"]
    for kw in keywords:
        if kw in line:
            return True
    if line.endswith("嗎？") or line.endswith("嗎?"):
        return True
    return False

def format_to_anki(note_text: str) -> tuple:
    """
    將原始文字 note_text 格式化成 (front, back)。
    """
    lines = note_text.split('\n')
    definition_lines = []
    synonyms_lines = []
    back_lines = []

    word = ""
    c2_ready = False
    in_synonyms = False
    in_definition = True

    for raw_line in lines:
        line = clean_additional_symbols(raw_line)
        if not line:
            continue
            
        if is_conversational_ending(line):
            # 遇到對話結尾就拋棄後面所有內容
            break

        if not c2_ready:
            clean_line = clean_markdown(line)
            parts = [p.strip() for p in clean_line.split(',', 1)]
            word = parts[0]
            if len(parts) > 1:
                definition_lines.append(parts[1])
            c2_ready = True
            continue

        if is_section_start(line, "同義詞"):
            in_definition = False
            in_synonyms = True
            content = extract_content_after_marker(clean_markdown(line), "同義詞")
            if content:
                synonyms_lines.extend(process_synonyms_fixed(content))
            continue

        if is_new_section(line) and not is_section_start(line, "同義詞"):
            in_synonyms = False
            in_definition = False
            
            clean_l = clean_markdown(line)
            # 給區段標題加上粗體
            back_lines.append(f"<b>{clean_l}</b>")
            continue

        if in_synonyms:
            synonyms_lines.extend(process_synonyms_fixed(line))
            continue

        if in_definition:
            definition_lines.append(clean_markdown(line))
        else:
            clean_l = clean_markdown(line)
            
            # 美化列表符號
            if clean_l.startswith('*') or clean_l.startswith('-'):
                clean_l = '• ' + clean_l[1:].strip()
                
            # 給記憶錨點等重點加上粗體
            if "記憶錨點" in clean_l or "常見搭配詞" in clean_l:
                # 若只有記憶錨點這幾個字是標題，可以整行粗體或部分
                # 這裡簡單把有記憶錨點的整行加粗或用特別格式
                clean_l = clean_l.replace("記憶錨點", "<b>記憶錨點</b>")
                
            back_lines.append(clean_l)

    # ======= 整理 c2 =======
    definition_html = "<br>".join(
        escape_html(d_line) for d_line in definition_lines if d_line
    )

    synonyms_html = ""
    if synonyms_lines:
        synonyms_html = "<br><br><b>同義詞:</b><br><ul>"
        for syn in synonyms_lines:
            syn = syn.strip()
            if not syn: continue
            syn_escaped = escape_html(syn)
            synonyms_html += f"<li>{syn_escaped}</li>"
        synonyms_html += "</ul>"

    c2_content_html = definition_html + synonyms_html

    front = f'<div style="text-align: left;">{{{{c1::{escape_html(word)}}}}}, {{{{c2::{c2_content_html}}}}}</div>'

    # ======= 背面 =======
    # 對每一行分別做 escape_html，確保原本的特殊符號 (如 <, >, &) 正確轉換
    # 如果該行是我們加入的 <b>...</b> 標籤，把標籤部分還原
    escaped_back_lines = []
    for b_line in back_lines:
        line_escaped = escape_html(b_line)
        # 還原 <b> 和 </b>
        line_escaped = line_escaped.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")
        escaped_back_lines.append(line_escaped)

    back_html = "<br>".join(escaped_back_lines)
    
    # 用 div 包住並強制靠左對齊，覆蓋 Anki 預設的置中
    back_html = f'<div style="text-align: left;">{back_html}</div>'

    return word, front, back_html

def generate_sapi_audio_base64(text: str) -> str:
    """使用 PowerShell 生成 Microsoft David Desktop (en) 語音的 Base64 編碼字串"""
    # 建立暫存檔
    temp_dir = tempfile.gettempdir()
    output_wav = os.path.join(temp_dir, "temp_anki_tts.wav")
    
    ps_script = f"""
Add-Type -AssemblyName System.Speech
$speak = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speak.SelectVoice('Microsoft David Desktop')
$speak.Rate = -2
$speak.SetOutputToWaveFile('{output_wav}')
$speak.Speak("{text}")
$speak.Dispose()
"""
    ps_path = os.path.join(temp_dir, "temp_tts_script.ps1")
    with open(ps_path, "w", encoding="utf-16") as f:
        f.write(ps_script)
    
    try:
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_path], check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        
        with open(output_wav, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        return encoded
    finally:
        if os.path.exists(ps_path):
            os.remove(ps_path)
        if os.path.exists(output_wav):
            os.remove(output_wav)
    return ""

def add_to_anki(deck_name: str, front: str, back: str, word: str = "") -> None:
    """
    使用 AnkiConnect 新增卡片。
    """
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

    # 如果有抓到單字，就讓他自動下載發音音檔並放在「背面額外」的結尾
    if word:
        safe_filename = word.replace(' ', '_').replace('/', '_')
        print("正在生成 Microsoft David Desktop 語音...")
        audio_b64 = generate_sapi_audio_base64(word)
        if audio_b64:
            note["audio"] = [{
                "data": audio_b64,
                "filename": f"sapi5_david_{safe_filename}.wav",
                "skipHash": "7e2c2f954ef6051373ba916f000168dc",
                "fields": [
                    "背面額外"
                ]
            }]

    payload = {
        "action": "addNotes",
        "version": 6,
        "params": {
            "notes": [note]
        }
    }
    
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("error") is None:
                print("卡片已成功新增！")
            else:
                print("新增失敗，錯誤原因：", result.get("error"))
        else:
            print("無法連接到 AnkiConnect，請檢查 Anki 是否正在運行。")
    except Exception as e:
        print(f"發生錯誤：{str(e)}")

if __name__ == "__main__":
    try:
        deck_name = "英文"  # 請更換成您自己的牌組名稱
        note_text = get_clipboard_text()
        print("原始輸入：\n", note_text)
        
        word, front, back = format_to_anki(note_text)
        print(f"\n解析單字: {word}")
        print("\n前面內容 (front):\n", front)
        print("\n背面內容 (back):\n", back)
        
        # 加入至 Anki
        add_to_anki(deck_name, front, back, word)

    except Exception as e:
        print("執行過程中出現錯誤：", str(e))
