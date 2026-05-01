import pygame
import math
import random
import time
import os

# グローバルな状態辞書（ゲーム画面と実況システムでデータを共有）
game_state = {
    "score": 0,
    "hp": 3,
    "ghost_distance": 1000,
    "speed_level": 0,
    "level_up_time": 0,
    "hit_effect": 0, # ダメージ時の演出用カウンター
    "gameover_bgm_played": False, # BGMが二重再生されないためのフラグ
    "is_playing": True
}

TILE_SIZE = 40
COLS, ROWS = 15, 11 

# UIのための上・下の余白サイズを設定（迷路を描画するY座標をずらします）
UI_TOP = 40
UI_BOTTOM = 40

def generate_maze(cols, rows):
    maze = [['W' for _ in range(cols)] for _ in range(rows)]
    
    def carve(x, y):
        maze[y][x] = '.'
        dirs = [(0, -2), (0, 2), (-2, 0), (2, 0)]
        random.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if 0 < nx < cols-1 and 0 < ny < rows-1 and maze[ny][nx] == 'W':
                maze[y + dy//2][x + dx//2] = '.'
                carve(nx, ny)
    carve(1, 1)
    
    for y in range(1, rows - 1):
        for x in range(1, cols - 1):
            if maze[y][x] == 'W':
                if maze[y-1][x] == '.' and maze[y+1][x] == '.':
                    if random.random() < 0.25:
                        maze[y][x] = '.'
                elif maze[y][x-1] == '.' and maze[y][x+1] == '.':
                    if random.random() < 0.25:
                        maze[y][x] = '.'
    
    maze[1][1] = '.' 
    maze[rows-2][cols-2] = '.'
    return ["".join(row) for row in maze]

def check_wall_collision(x, y, radius, maze):
    points = [
        (x - radius + 2, y - radius + 2),
        (x + radius - 2, y - radius + 2),
        (x - radius + 2, y + radius - 2),
        (x + radius - 2, y + radius - 2)
    ]
    for px, py in points:
        tx, ty = int(px // TILE_SIZE), int(py // TILE_SIZE)
        if ty < 0 or ty >= len(maze) or tx < 0 or tx >= len(maze[0]):
            return True
        if maze[ty][tx] == 'W':
            return True
    return False

def run_game():
    pygame.init()
    
    # 画面サイズを(UI_TOP + 迷路領域 + UI_BOTTOM)で設計）
    WIDTH = COLS * TILE_SIZE
    HEIGHT = ROWS * TILE_SIZE + UI_TOP + UI_BOTTOM
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("自動生成迷路アクション")
    clock = pygame.time.Clock()

    # --------- BGMの読み込みと再生 ---------
    if os.path.exists("bgm.mp3"):
        try:
            pygame.mixer.music.load("bgm.mp3")
            # 実況や効果音を邪魔しないよう、BGMはかなり控えめな音量に設定（0.0〜1.0で指定可能）
            pygame.mixer.music.set_volume(0.1)
            pygame.mixer.music.play(-1) # -1は無限ループ再生
        except Exception as e:
            print(f"BGMの再生に失敗しました: {e}")
    else:
        print("[お知らせ] bgm.mp3 が同じフォルダに見つかりません。音楽なしで無音進行します。")

    # --------- 効果音(SE)の事前読み込み ---------
    damage_sfx = None
    if os.path.exists("damage.wav"):
        try:
            damage_sfx = pygame.mixer.Sound("damage.wav")
            damage_sfx.set_volume(0.8)
        except Exception as e:
            print(f"ダメージ音(WAV)の読み込みに失敗: {e}")
    elif os.path.exists("damage.mp3"):
        try:
            damage_sfx = pygame.mixer.Sound("damage.mp3")
            damage_sfx.set_volume(0.8)
        except Exception as e:
            print(f"ダメージ音(MP3)の読み込みに失敗: {e}")

    # --------- アイテム取得音(SE)の事前読み込み ---------
    get_sfx = None
    if os.path.exists("get.wav"):
        try:
            get_sfx = pygame.mixer.Sound("get.wav")
            get_sfx.set_volume(0.5)
        except Exception as e:
            pass
    elif os.path.exists("get.mp3"):
        try:
            get_sfx = pygame.mixer.Sound("get.mp3")
            get_sfx.set_volume(0.5)
        except Exception as e:
            pass

    # --------- 全ドット回収音(ボーナスSE)の事前読み込み ---------
    clear_sfx = None
    if os.path.exists("clear.wav"):
        try:
            clear_sfx = pygame.mixer.Sound("clear.wav")
            clear_sfx.set_volume(0.8)
        except Exception as e:
            pass
    elif os.path.exists("clear.mp3"):
        try:
            clear_sfx = pygame.mixer.Sound("clear.mp3")
            clear_sfx.set_volume(0.8)
        except Exception as e:
            pass

    maze = generate_maze(COLS, ROWS)

    valid_tiles = []
    for r in range(ROWS):
        for c in range(COLS):
            if maze[r][c] == '.':
                valid_tiles.append((c * TILE_SIZE + TILE_SIZE//2, r * TILE_SIZE + TILE_SIZE//2))

    player_x, player_y = valid_tiles[0]
    player_speed = 4.0
    player_radius = 10  

    ghost_radius = 10
    farthest_tiles = sorted(valid_tiles, key=lambda t: -math.hypot(t[0]-player_x, t[1]-player_y))
    ghosts = [
        {"x": farthest_tiles[0][0], "y": farthest_tiles[0][1], "dx": 0.0, "dy": 0.0},
        {"x": farthest_tiles[1][0], "y": farthest_tiles[1][1], "dx": 0.0, "dy": 0.0},
        {"x": farthest_tiles[2][0], "y": farthest_tiles[2][1], "dx": 0.0, "dy": 0.0}
    ]
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    dots = []
    def spawn_dots():
        nonlocal dots
        dots = []
        for row_idx, row in enumerate(maze):
            for col_idx, char in enumerate(row):
                if char == '.':
                    dots.append({"x": col_idx * TILE_SIZE + TILE_SIZE // 2, "y": row_idx * TILE_SIZE + TILE_SIZE // 2})
    spawn_dots()
    # 初回（ゲーム開始時）のみ、プレイヤーの重なっている場所のエサをあらかじめ取り除く
    dots = [d for d in dots if not (d["x"] == player_x and d["y"] == player_y)]
    dot_radius = 4

    font = pygame.font.SysFont(None, 34)
    large_font = pygame.font.SysFont(None, 78)
    running = True
    start_time = time.time()

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                game_state["is_playing"] = False

        if game_state["hp"] <= 0:
            # ゲームオーバー画面に入った瞬間に1回だけ特別なBGMを流す
            if not game_state["gameover_bgm_played"]:
                game_state["gameover_bgm_played"] = True
                pygame.mixer.music.stop() # プレイ中のBGMを止める
                if os.path.exists("gameover.mp3"):
                    try:
                        pygame.mixer.music.load("gameover.mp3")
                        pygame.mixer.music.play()
                    except:
                        pass
                else:
                    print("[お知らせ] gameover.mp3 が見つかりません。")
            
            screen.fill((0, 0, 0))
            text = large_font.render("GAME OVER", True, (255, 0, 0))
            score_res = font.render(f"Score: {game_state['score']}", True, (255, 255, 255))
            screen.blit(text, (WIDTH//2 - 160, HEIGHT//2 - 40))
            screen.blit(score_res, (WIDTH//2 - 60, HEIGHT//2 + 30))
            pygame.display.flip()
            clock.tick(60)
            continue

        keys = pygame.key.get_pressed()
        next_x, next_y = player_x, player_y
        
        if keys[pygame.K_LEFT]: next_x -= player_speed
        if keys[pygame.K_RIGHT]: next_x += player_speed
        if keys[pygame.K_UP]: next_y -= player_speed
        if keys[pygame.K_DOWN]: next_y += player_speed

        if not check_wall_collision(next_x, player_y, player_radius, maze):
            player_x = next_x
        if not check_wall_collision(player_x, next_y, player_radius, maze):
            player_y = next_y

        min_ghost_dist = 9999

        # スピードレベル計算
        elapsed_time = time.time() - start_time
        speed_level = int(elapsed_time // 20.0)
        
        if speed_level > game_state["speed_level"]:
            game_state["speed_level"] = speed_level
            game_state["level_up_time"] = time.time()

        current_ghost_speed = min(1.0 + speed_level * 0.5, player_speed)

        for g in ghosts:
            speed = current_ghost_speed
            
            tx, ty = int(g["x"] // TILE_SIZE), int(g["y"] // TILE_SIZE)
            cx, cy = tx * TILE_SIZE + TILE_SIZE // 2, ty * TILE_SIZE + TILE_SIZE // 2
            
            at_center = math.hypot(g["x"] - cx, g["y"] - cy) < speed + 1
            
            if at_center and random.random() < 0.1:
                possible_dirs = []
                for d in directions:
                    if not check_wall_collision(cx + d[0]*15, cy + d[1]*15, ghost_radius, maze):
                        possible_dirs.append(d)
                if possible_dirs:
                    best_dir = possible_dirs[0]
                    min_d = 9999
                    for d in possible_dirs:
                        dist_to_p = math.hypot(player_x - (cx+d[0]*20), player_y - (cy+d[1]*20))
                        if dist_to_p < min_d:
                            min_d = dist_to_p
                            best_dir = d
                    g["dx"], g["dy"] = best_dir[0], best_dir[1]
                    g["x"], g["y"] = cx, cy

            if g["dx"] == 0 and g["dy"] == 0:
                d = random.choice(directions)
                g["dx"], g["dy"] = d[0], d[1]

            next_gx = g["x"] + (g["dx"] * speed)
            next_gy = g["y"] + (g["dy"] * speed)

            if not check_wall_collision(next_gx, next_gy, ghost_radius + 1, maze):
                g["x"] = next_gx
                g["y"] = next_gy
            else:
                g["x"], g["y"] = cx, cy
                random.shuffle(directions)
                for d in directions:
                    if not check_wall_collision(cx + d[0]*15, cy + d[1]*15, ghost_radius + 1, maze):
                        g["dx"], g["dy"] = d[0], d[1]
                        break

            dist = math.hypot(player_x - g["x"], player_y - g["y"])
            if dist < min_ghost_dist:
                min_ghost_dist = dist

            if dist < player_radius + ghost_radius:
                # 【追加】接触時にダメージ処理と、画面を揺らす&光らせる演出のフラグを立てる
                game_state["hp"] -= 1
                game_state["hit_effect"] = 15 # 15フレーム分の演出
                
                if damage_sfx:
                    damage_sfx.play() # ダメージ音を鳴らす
                
                farthest = max(valid_tiles, key=lambda t: math.hypot(t[0]-player_x, t[1]-player_y))
                g["x"], g["y"] = farthest[0], farthest[1]

        game_state["ghost_distance"] = min_ghost_dist

        # --------- ドット計算 ---------
        new_dots = []
        for dot in dots:
            dot_dist = math.hypot(player_x - dot["x"], player_y - dot["y"])
            if dot_dist < player_radius + dot_radius + 5:
                game_state["score"] += 10
                if get_sfx:
                    get_sfx.play() # アイテム取得音を鳴らす
            else:
                new_dots.append(dot)
        dots = new_dots

        if len(dots) == 0:
            game_state["score"] += 500
            game_state["clear_effect"] = 90 # 約1.5秒間の達成感演出をトリガー
            if clear_sfx:
                clear_sfx.play() # ボーナス音を再生
            spawn_dots()

        # --------- 描画処理 ---------
        screen.fill((0, 0, 0))
        
        # 画面揺れ（シェイク）効果の計算
        shake_x, shake_y = 0, 0
        if game_state["hit_effect"] > 0:
            game_state["hit_effect"] -= 1
            # -8ピクセルから8ピクセルの間でランダムに揺らす
            shake_x = random.randint(-8, 8)
            shake_y = random.randint(-8, 8)

        # 迷路の描画（Y座標に UI_TOP を足して全体を下にずらし、さらにシェイクの影響を受ける）
        for row_idx, row in enumerate(maze):
            for col_idx, char in enumerate(row):
                if char == 'W':
                    wx = col_idx * TILE_SIZE + shake_x
                    wy = row_idx * TILE_SIZE + UI_TOP + shake_y
                    pygame.draw.rect(screen, (0, 0, 150), (wx, wy, TILE_SIZE, TILE_SIZE))

        # ドット描画
        for dot in dots:
            pygame.draw.circle(screen, (255, 255, 255), (int(dot["x"]) + shake_x, int(dot["y"]) + UI_TOP + shake_y), dot_radius)
        
        # ゴースト描画
        for g in ghosts:
            pygame.draw.circle(screen, (255, 0, 0), (int(g["x"]) + shake_x, int(g["y"]) + UI_TOP + shake_y), ghost_radius)
            
        # プレイヤー描画
        pygame.draw.circle(screen, (255, 255, 0), (int(player_x) + shake_x, int(player_y) + UI_TOP + shake_y), player_radius)

        # ダメージ時の全体赤フラッシュ演出
        if game_state.get("hit_effect", 0) > 0:
            flash_surface = pygame.Surface((WIDTH, HEIGHT))
            flash_surface.set_alpha(100) # 半透明にする
            flash_surface.fill((255, 0, 0)) # 赤色
            screen.blit(flash_surface, (0, 0))

        # 全ドット取得時の達成感演出（黄金フラッシュ＋テキストアニメーション）
        if game_state.get("clear_effect", 0) > 0:
            game_state["clear_effect"] -= 1
            # 時間経過でスッと透過して消える光演出
            alpha = min(150, game_state["clear_effect"] * 3)
            clear_flash = pygame.Surface((WIDTH, HEIGHT))
            clear_flash.set_alpha(alpha)
            clear_flash.fill((255, 255, 100)) # 輝く黄色
            screen.blit(clear_flash, (0, 0))
            
            # 目立つボーナス文字
            ac_text = large_font.render("ALL RECOVER BONUS!!", True, (255, 255, 255))
            ac_rect = ac_text.get_rect(center=(WIDTH//2, HEIGHT//2))
            # 時間経過で少しずつ上に浮かび上がるアニメーション
            ac_rect.y -= (90 - game_state["clear_effect"]) // 2
            
            # 文字を立体的に見せるオレンジの影を追加
            shadow_text = large_font.render("ALL RECOVER BONUS!!", True, (255, 100, 0))
            screen.blit(shadow_text, (ac_rect.x + 4, ac_rect.y + 4))
            screen.blit(ac_text, ac_rect)

        # --------- UI領域の描画 (画面上部と下部は別枠にするため黒帯で蓋をする) ---------
        # 上のUI背景（揺れの影響を受けないよう最後に描画）
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, WIDTH, UI_TOP))
        # 下のUI背景
        pygame.draw.rect(screen, (0, 0, 0), (0, HEIGHT - UI_BOTTOM, WIDTH, UI_BOTTOM))

        # 【変更】ScoreとLVの文字を上部枠内に移動
        score_text = font.render(f"Score: {game_state['score']}    LV: {game_state['speed_level'] + 1}", True, (255, 255, 255))
        screen.blit(score_text, (10, 10))

        # 【変更】文字のHPではなく、体力バー（緑色と灰色の四角）で視覚的に表現する
        hp_label = font.render("HP:", True, (255, 255, 255))
        screen.blit(hp_label, (350, 10))
        for i in range(3):
            # HPが残っている部分は緑、減っている部分は灰色で描画
            color = (0, 255, 0) if i < game_state["hp"] else (80, 80, 80)
            pygame.draw.rect(screen, color, (400 + i * 35, 12, 30, 20))

        # レベルアップ時には画面真ん中にデカ字で表示
        if time.time() - game_state["level_up_time"] < 2.0:
            lu_text = large_font.render("SPEED UP!!", True, (255, 255, 0))
            screen.blit(lu_text, (WIDTH//2 - 130, HEIGHT//2 - 30))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
