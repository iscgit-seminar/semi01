import threading
import time
from game_core import run_game, game_state
from commentary import play_voice, generate_comment

def commentary_loop():
    """
    バックグラウンドで動き続ける実況処理のループ
    """
    time.sleep(2)
    play_voice("ゲームスタートなのだ！僕が実況するのだ！")
    time.sleep(4)
    
    while game_state["is_playing"]:
        if game_state["hp"] <= 0:
            play_voice("ゲームオーバーなのだ。残念なのだ。")
            break
            
        hp = game_state["hp"]
        speed_level = game_state["speed_level"]
        current_score = game_state["score"]
        ghost_dist = game_state["ghost_distance"]
        
        # 通常の定期的な実況を呼び出す
        text = generate_comment(current_score, hp, ghost_dist, is_speed_up=False)
        if text:
            print(f"[定期実況] {text}")
            play_voice(text)
            
        # 待機＆割り込みイベントの検知ループ
        wait_time = 5.0
        start_wait = time.time()
        while time.time() - start_wait < wait_time:
            if not game_state["is_playing"]:
                break
                
            # HPが減った瞬間を検知
            if game_state["hp"] < hp:
                print("※HP減少を検知！割り込みます")
                # ループを抜けて外側の定期監視に戻ることで実況を強制発生させる
                break
                
            # スピードレベルが上がった瞬間を検知
            if game_state["speed_level"] > speed_level:
                print("※スピードアップを検知！割り込んで実況！")
                text = generate_comment(current_score, game_state["hp"], ghost_dist, is_speed_up=True)
                if text:
                    print(f"[割り込み実況] {text}")
                    play_voice(text)
                
                # イベントを処理したので基準値を更新する
                speed_level = game_state["speed_level"]
                hp = game_state["hp"] # HP判定の誤爆を防ぐため
                
                # スピードアップ実況を喋った直後なので、そこから新たに5秒待機するようにリセット
                start_wait = time.time()
            
            time.sleep(0.1)

if __name__ == "__main__":
    print("--- 自動実況システムを起動します ---")
    
    comment_thread = threading.Thread(target=commentary_loop, daemon=True)
    comment_thread.start()
    
    run_game()
