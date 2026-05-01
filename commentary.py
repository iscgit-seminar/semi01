import requests
import pygame
import io

SPEAKER_ID = 3
VOICEVOX_URL = "http://127.0.0.1:50021"

def play_voice(text):
    """
    VOICEVOXにテキストを送って音声を生成し、Pygameを使って再生する関数
    """
    try:
        query_payload = {"text": text, "speaker": SPEAKER_ID}
        res_query = requests.post(f"{VOICEVOX_URL}/audio_query", params=query_payload)
        res_query.raise_for_status()
        
        synth_payload = {"speaker": SPEAKER_ID}
        res_synth = requests.post(f"{VOICEVOX_URL}/synthesis", params=synth_payload, json=res_query.json())
        res_synth.raise_for_status()
        
        sound = pygame.mixer.Sound(io.BytesIO(res_synth.content))
        
        # 【重要】もし前の音声がまだ再生中なら強制的にストップさせ、音声が被らないようにする
        pygame.mixer.stop()
        
        sound.play()
    except Exception as e:
        print(f"\n[エラー] 音声生成に失敗しました: {e}\n")

# =========================================================
# ↓↓↓ 学生がプログラミング（ルールを追加）するメイン部分 ↓↓↓
# =========================================================
# 【追加ルール】引数に is_speed_up を追加しました
def generate_comment(score, hp, ghost_distance, is_speed_up):
    import random
    
    # ルール1: スピードアップした瞬間！
    if is_speed_up:
        return "敵の動きが速くなったのだ！気をつけるのだ！"

    # ルール2: HP（残機）が残り1になったら
    elif hp == 1:
        return "あと1回ぶつかったらゲームオーバーなのだ！逃げるのだ！"
    
    # ルール3: ゴーストが近づいてきたら
    elif ghost_distance < 80:
        return "お化けが迫っているのだ！危ないのだ！"
        
    # ルール4: スコアが良い時
    elif score >= 50:
        return f"すごいのだ！{score}点突破なのだ！"
        
    # 通常時
    else:
        comments = [
            "パクパク食べるのだ", 
            "右、左、焦らず進むのだ", 
            "僕の実況がついているから大丈夫なのだ"
        ]
        return random.choice(comments)
