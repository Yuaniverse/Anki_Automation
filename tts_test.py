import subprocess
import os
import base64

def generate_sapi_audio(text, output_file):
    # PowerShell script to generate TTS using SAPI5
    ps_script = f"""
Add-Type -AssemblyName System.Speech
$speak = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speak.SelectVoice('Microsoft David Desktop')
$speak.Rate = -2
$speak.SetOutputToWaveFile('{output_file}')
$speak.Speak('{text}')
$speak.Dispose()
"""
    ps_path = "temp_tts.ps1"
    with open(ps_path, "w", encoding="utf-16") as f:
        f.write(ps_script)
    
    # Run the script
    subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_path], check=True)
    os.remove(ps_path)

if __name__ == "__main__":
    generate_sapi_audio("Hello World. This is Microsoft David Desktop.", "C:\\Users\\esp02\\Desktop\\Anki_Automation\\test_david.wav")
    print("Audio generated successfully!")
