import math
import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5  # 爆弾の数
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん（右向き）
    imgs = {  # 0度から反時計回りに定義
        (+5, 0): img,  # 右
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
        (-5, 0): img0,  # 左
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),  # 下
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),  # 右下
    }

    def __init__(self, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数 xy：こうかとん画像の初期位置座標タプル
        """
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.dire = (+5, 0)  # こうかとんの向き（デフォルトは右向き）

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.img = __class__.imgs[tuple(sum_mv)]
            self.dire = tuple(sum_mv)  # 移動したら，向きを更新する
        screen.blit(self.img, self.rct)


class Beam:
    """
    こうかとんが放つビームに関するクラス
    """
    def __init__(self, bird: "Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        self.vx, self.vy = bird.dire  # こうかとんが向いている方向をビームの速度にする
        angle = math.degrees(math.atan2(-self.vy, self.vx))  # 直交座標(x, -y)から角度に変換
        self.img = pg.transform.rotozoom(pg.image.load("fig/beam.png"), angle, 1.0)
        self.rct = self.img.get_rect()
        # こうかとんの大きさと向きを考慮して，ビームの初期位置を決める
        self.rct.centerx = bird.rct.centerx + bird.rct.width * self.vx // 5
        self.rct.centery = bird.rct.centery + bird.rct.height * self.vy // 5

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        if check_bound(self.rct) == (True, True):
            self.rct.move_ip(self.vx, self.vy)
            screen.blit(self.img, self.rct)


class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        """
        引数に基づき爆弾円Surfaceを生成する
        引数1 color：爆弾円の色タプル
        引数2 rad：爆弾円の半径
        """
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Score:
    """
    打ち落とした爆弾の数をスコアとして表示するクラス
    """
    def __init__(self):
        """
        フォント，文字色，スコアの初期値を設定し，文字列Surfaceを生成する
        """
        self.fonto = pg.font.Font(None, 50)
        self.color = (0, 0, 255)  # 青
        self.score = 0
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = 100, HEIGHT - 50  # 画面左下

    def update(self, screen: pg.Surface):
        """
        現在のスコアを表示する文字列Surfaceを生成し，画面に転送する
        引数 screen：画面Surface
        """
        self.img = self.fonto.render(f"Score: {self.score}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = 100, HEIGHT - 50
        screen.blit(self.img, self.rct)


class Explosion:
    """
    爆弾が撃ち落とされたときの爆発エフェクトに関するクラス
    """
    def __init__(self, bomb: "Bomb"):
        """
        爆発画像Surfaceのリストを生成し，爆発した爆弾の位置に配置する
        引数 bomb：爆発した爆弾（Bombインスタンス）
        """
        img = pg.image.load("fig/explosion.gif")
        self.imgs = [img, pg.transform.flip(img, True, True)]  # 元画像と上下左右反転した画像
        self.rct = self.imgs[0].get_rect()
        self.rct.center = bomb.rct.center
        self.life = 30  # 爆発時間

    def update(self, screen: pg.Surface):
        """
        爆発時間を1減算し，残っていれば画像を交互に切り替えて表示する
        引数 screen：画面Surface
        """
        self.life -= 1
        if self.life > 0:
            screen.blit(self.imgs[self.life // 10 % 2], self.rct)


class Timer:
    """
    ゲーム開始からの経過時間（秒）を画面左上に表示するクラス
    """
    def __init__(self):
        """
        フォント，文字色，開始時刻を設定し，文字列Surfaceを生成する
        """
        self.fonto = pg.font.Font(None, 50)
        self.color = (0, 0, 0)  # 黒
        self.start = time.time()
        self.sec = 0
        self.img = self.fonto.render(f"Time: {self.sec}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = 100, 50  # 画面左上

    def update(self, screen: pg.Surface):
        """
        経過時間を更新し，文字列Surfaceを画面に転送する
        引数 screen：画面Surface
        """
        self.sec = int(time.time() - self.start)
        self.img = self.fonto.render(f"Time: {self.sec}", 0, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = 100, 50
        screen.blit(self.img, self.rct)


def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))    
    bg_img = pg.image.load("fig/pg_bg.jpg")
    bird = Bird((300, 200))
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    beams = []  # 複数のBeamインスタンスを扱うためのリスト
    explosions = []  # Explosionインスタンス用のリスト
    score = Score()
    timer = Timer()
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                # スペースキー押下でBeamインスタンス生成，リストにappend
                beams.append(Beam(bird))
        screen.blit(bg_img, [0, 0])

        for bomb in bombs:
            if bird.rct.colliderect(bomb.rct):
                # ゲームオーバー時に，こうかとん画像を切り替え，1秒間表示させる
                bird.change_img(8, screen)
                fonto = pg.font.Font(None, 80)
                txt = fonto.render("Game Over", True, (255, 0, 0))
                screen.blit(txt, [WIDTH//2-150, HEIGHT//2])
                pg.display.update()
                time.sleep(1)
                return

        for i in range(len(bombs)):
            for j in range(len(beams)):
                if bombs[i] is not None and beams[j] is not None:
                    if beams[j].rct.colliderect(bombs[i].rct):
                        # ビームが爆弾に当たったら，爆発させ，両方消滅させ，こうかとんが喜ぶ
                        explosions.append(Explosion(bombs[i]))
                        beams[j] = None
                        bombs[i] = None
                        bird.change_img(6, screen)
                        score.score += 1  # スコアアップ
        bombs = [bomb for bomb in bombs if bomb is not None]
        beams = [beam for beam in beams if beam is not None]
        # 画面の範囲外に出たビームをリストから削除する
        beams = [beam for beam in beams if check_bound(beam.rct) == (True, True)]
        # 爆発時間が残っているExplosionだけのリストにする
        explosions = [exp for exp in explosions if exp.life > 0]

        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        for beam in beams:
            beam.update(screen)
        for bomb in bombs:
            bomb.update(screen)
        for exp in explosions:
            exp.update(screen)
        score.update(screen)
        timer.update(screen)

        if len(bombs) == 0:
            # 爆弾をすべて打ち落としたらゲームクリア
            fonto = pg.font.Font(None, 80)
            txt = fonto.render("Game Clear!", True, (255, 255, 0))
            screen.blit(txt, [WIDTH//2-170, HEIGHT//2])
            pg.display.update()
            time.sleep(2)
            return

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()