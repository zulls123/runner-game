import pgzrun
from pygame import Rect
import sys

# --- window ---
WIDTH, HEIGHT = 800, 600

# --- scenes ---
scene = "MENU"   # MENU | GAME | WIN

# --- audio ---
sound_enabled = True
menu_channel = None
game_channel = None
SFX_VOLUME = 0.95

def stop_channel(which):
    """tiny helper to stop a channel if it exists"""
    global menu_channel, game_channel
    try:
        if which == "menu" and menu_channel:
            menu_channel.stop()
            menu_channel = None
        elif which == "game" and game_channel:
            game_channel.stop()
            game_channel = None
    except Exception:
        if which == "menu":
            menu_channel = None
        else:
            game_channel = None

def play_menu():
    """menu bgm (kept as sound so we can re-trigger when it ends)"""
    global menu_channel
    if not sound_enabled:
        return
    try:
        stop_channel("game")
        if menu_channel is None or not menu_channel.get_busy():
            menu_channel = sounds.menu_theme.play()
    except Exception:
        menu_channel = None

def play_game():
    """in-game bgm"""
    global game_channel
    if not sound_enabled:
        return
    try:
        stop_channel("menu")
        if game_channel is None or not game_channel.get_busy():
            game_channel = sounds.game_theme.play()
    except Exception:
        game_channel = None

def stop_all_bgm():
    stop_channel("menu")
    stop_channel("game")

def loop_menu_if_needed():
    if not sound_enabled:
        return
    try:
        global menu_channel
        if menu_channel is None or not menu_channel.get_busy():
            menu_channel = sounds.menu_theme.play()
    except Exception:
        pass

def loop_game_if_needed():
    if not sound_enabled:
        return
    try:
        global game_channel
        if game_channel is None or not game_channel.get_busy():
            game_channel = sounds.game_theme.play()
    except Exception:
        pass

def sfx(name, vol=SFX_VOLUME):
    if not sound_enabled:
        return
    try:
        snd = getattr(sounds, name)
        snd.set_volume(vol)
        snd.play()
    except Exception:
        pass

# --- game state ---
gravity = 1
score = 0
game_over = False
played_hit_sfx = False

FPS = 60
TARGET_TIME_S = 5
TARGET_SCORE = 2
elapsed_frames = 0

WORLD_SCROLL = 6
PLAYER_MIN_X = 80
PLAYER_MAX_X = 220
PLAYER_SPEED  = 4

# jump tuning
MAX_AIR_BOOSTS = 3
BOOST_POWER    = -4
MAX_UP_VEL     = -20

# --- tiny animation helper ---
class Animation:
    def __init__(self, frames, step=6):
        self.frames = frames or []
        self.step   = max(1, int(step))
        self.tick   = 0
        self.idx    = 0

    def advance(self):
        self.tick += 1
        if self.frames and self.tick % self.step == 0:
            self.idx = (self.idx + 1) % len(self.frames)

    @property
    def frame(self):
        if not self.frames:
            return None
        return self.frames[self.idx]

# --- player ---
class Player:
    GROUND_Y = 350

    def __init__(self, x, idle_frame, run_frames, jump_frame=None):
        self.idle_frame = idle_frame
        self.idle_tick  = 0
        self.run_anim   = Animation(run_frames, step=4)
        self.jump_frame = jump_frame or (run_frames[0] if run_frames else idle_frame)

        self.actor = Actor(idle_frame)
        self.actor.pos = (x, self.GROUND_Y)

        self.vy = 0
        self.state = "IDLE"      # IDLE | RUN | JUMP | DUCK
        self.is_ducking = False
        self.air_boosts = 0

    def on_ground(self):
        return self.actor.y >= self.GROUND_Y

    def set_state(self, s):
        self.state = s

    def duck(self, on=True):
        # only duck on ground
        if on and self.on_ground():
            self.is_ducking = True
            self.state = "DUCK"
            self.actor.image = 'slide_005'
            self.actor.y = self.GROUND_Y
            self.vy = 0
        else:
            self.is_ducking = False
            if self.on_ground():
                self.state = "RUN"

    def jump(self, power=-15):
        if self.on_ground() and not self.is_ducking:
            self.vy = power
            self.state = "JUMP"
            self.air_boosts = MAX_AIR_BOOSTS

    def air_boost(self):
        if not self.on_ground() and self.air_boosts > 0:
            self.vy += BOOST_POWER
            if self.vy < MAX_UP_VEL:
                self.vy = MAX_UP_VEL
            self.air_boosts -= 1

    def update(self):
        if self.state == "IDLE":
            # simple “breathing” bob with a single idle frame
            self.idle_tick += 1
            offset = 2 if ((self.idle_tick // 30) % 2 == 0) else -2
            self.actor.image = self.idle_frame
            self.actor.y = self.GROUND_Y + offset
            self.vy = 0
            return

        if self.state == "DUCK":
            self.actor.image = 'slide_005'
            self.actor.y = self.GROUND_Y
            self.vy = 0
            return

        if self.state == "RUN":
            self.run_anim.advance()
            self.actor.image = self.run_anim.frame
        elif self.state == "JUMP":
            self.actor.image = self.jump_frame

        # vertical motion
        self.actor.y += self.vy
        self.vy += gravity

        if self.actor.y > self.GROUND_Y:
            self.actor.y = self.GROUND_Y
            self.vy = 0
            if not self.is_ducking:
                self.state = "RUN"
            self.air_boosts = MAX_AIR_BOOSTS

    def draw(self):
        self.actor.draw()

    def colliderect(self, other_actor):
        return self.actor.colliderect(other_actor)

IDLE_FRAME = 'idle__000'
RUN_FRAMES = ['run__000','run__001','run__002','run__003','run__004',
              'run__005','run__006','run__007','run__008','run__009']
player = Player(100, IDLE_FRAME, RUN_FRAMES, jump_frame='run__004')

# --- enemies ---
class EnemyBase:
    GROUND_Y = 373  # sit on the “grass” band

    def __init__(self, frames, scroll=WORLD_SCROLL, move_step=6, idle_step=10):
        self.move_anim = Animation(frames, step=move_step)
        self.idle_anim = Animation([frames[0]], step=idle_step) if frames else Animation([], idle_step)
        self.actor = Actor(frames[0])
        self.state = "idle"
        self._timer = 0
        self.scroll = scroll

    def set_image(self):
        if self.state == "idle":
            self.actor.image = self.idle_anim.frame
        else:
            self.move_anim.advance()
            self.actor.image = self.move_anim.frame

    def update(self):
        raise NotImplementedError

    def draw(self):
        self.actor.draw()

    def colliderect(self, other):
        return self.actor.colliderect(other)

class GroundPatrol(EnemyBase):
    """horizontal oscillation inside a moving band, so no 'blink' at edges"""
    def __init__(self, x, xmin, xmax, speed=2.25):
        super().__init__(["blockerbody", "blockermad", "blockersad"], move_step=8, idle_step=12)
        self.actor.pos = (x, self.GROUND_Y)
        self.vx = speed
        self.xmin, self.xmax = xmin, xmax

    def update(self):
        self._timer += 1
        # drift left with the world
        self.actor.x -= self.scroll
        self.xmin    -= self.scroll
        self.xmax    -= self.scroll

        if self.state == "idle":
            self.set_image()
            if self._timer > 18:
                self.state = "move"
                self._timer = 0
        else:
            self.actor.x += self.vx
            if self.actor.x < self.xmin or self.actor.x > self.xmax:
                self.actor.x = max(self.xmin, min(self.actor.x, self.xmax))
                self.vx *= -1
                self.state = "idle"
                self._timer = 0
            self.set_image()

class GroundBouncer(EnemyBase):
    """snakeslime that rises/falls slowly; longer at the top so you can duck under"""
    def __init__(self, x, ymin, ymax, vy=1.5, top_hold_frames=80, bottom_hold_frames=30):
        super().__init__(["snakeslime", "snakeslime_ani"], move_step=8, idle_step=12)
        self.actor.pos = (x, self.GROUND_Y)
        self.vy = -abs(vy)  # start going up
        self.ymin = ymin
        self.ymax = ymax
        self.top_hold_frames = top_hold_frames
        self.bottom_hold_frames = bottom_hold_frames
        self._next_hold = 0
        self.state = "move"
        self.scroll = 2.5    # approaches slower than patrol

    def update(self):
        self._timer += 1
        self.actor.x -= self.scroll

        if self.state == "idle":
            if self._timer > self._next_hold:
                self.state = "move"
                self._timer = 0
        else:
            self.actor.y += self.vy
            if self.actor.y <= self.ymin:
                self.actor.y = self.ymin
                self.vy *= -1
                self.state = "idle"
                self._timer = 0
                self._next_hold = self.top_hold_frames
            elif self.actor.y >= self.ymax:
                self.actor.y = self.ymax
                self.vy *= -1
                self.state = "idle"
                self._timer = 0
                self._next_hold = self.bottom_hold_frames

        self.set_image()

# containers
enemies_patrol = []
enemies_bounce = []
spawn_timer_patrol = 0
spawn_timer_bounce = 0

# --- menu ui ---
BTN_W, BTN_H, BTN_GAP = 320, 60, 18
btn_start = Rect((WIDTH//2 - BTN_W//2, 220), (BTN_W, BTN_H))
btn_sound = Rect((WIDTH//2 - BTN_W//2, 220 + BTN_H + BTN_GAP), (BTN_W, BTN_H))
btn_exit  = Rect((WIDTH//2 - BTN_W//2, 220 + 2*(BTN_H + BTN_GAP)), (BTN_W, BTN_H))

def reset_game():
    global score, game_over, played_hit_sfx, elapsed_frames
    global enemies_patrol, enemies_bounce, spawn_timer_patrol, spawn_timer_bounce
    score = 0
    game_over = False
    played_hit_sfx = False
    elapsed_frames = 0

    enemies_patrol.clear()
    enemies_bounce.clear()
    spawn_timer_patrol = 0
    spawn_timer_bounce = 0

    player.actor.x, player.actor.y = 100, player.GROUND_Y
    player.vy = 0
    player.is_ducking = False
    player.air_boosts = MAX_AIR_BOOSTS
    player.set_state("RUN")

# --- input ---
def on_mouse_down(pos):
    global scene, sound_enabled
    if scene == "MENU":
        if btn_start.collidepoint(pos):
            if sound_enabled:
                stop_channel("menu")
                play_game()
            reset_game()
            scene = "GAME"
        elif btn_sound.collidepoint(pos):
            sound_enabled = not sound_enabled
            if sound_enabled:
                if scene == "MENU":
                    play_menu()
                elif scene == "GAME":
                    play_game()
            else:
                stop_all_bgm()
        elif btn_exit.collidepoint(pos):
            stop_all_bgm()
            sys.exit(0)

def on_key_down(key):
    global scene
    if scene == "GAME" and not game_over:
        if key == keys.SPACE:
            if player.on_ground():
                player.jump()
                sfx('jump')
            else:
                player.air_boost()
                sfx('jump')
        elif key == keys.DOWN:
            player.duck(True)

    if scene == "GAME" and game_over and key == keys.R:
        reset_game()
        if sound_enabled:
            play_game()

    if scene == "WIN":
        if key == keys.R:
            reset_game()
            if sound_enabled:
                play_game()
            scene = "GAME"
        elif key == keys.ESCAPE:
            scene = "MENU"
            if sound_enabled:
                stop_channel("game")
                play_menu()

    if scene == "GAME" and key == keys.ESCAPE:
        scene = "MENU"
        if sound_enabled:
            stop_channel("game")
            play_menu()

def on_key_up(key):
    if scene == "GAME" and key == keys.DOWN and not game_over:
        player.duck(False)

# --- update/draw ---
def update():
    global scene, score, game_over, played_hit_sfx, elapsed_frames
    global spawn_timer_patrol, spawn_timer_bounce

    if scene == "MENU":
        loop_menu_if_needed()
        player.set_state("IDLE")
        player.update()
        return

    if scene == "WIN":
        return

    loop_game_if_needed()
    if game_over:
        return

    # win
    elapsed_frames += 1
    if (elapsed_frames // FPS) >= TARGET_TIME_S or score >= TARGET_SCORE:
        scene = "WIN"
        return

    # player
    if not player.is_ducking:
        player.set_state("JUMP" if not player.on_ground() else "RUN")
    player.update()

    # tiny left/right shimmy band
    if not player.is_ducking:
        if keyboard.left:
            player.actor.x = max(PLAYER_MIN_X, player.actor.x - PLAYER_SPEED)
        if keyboard.right:
            player.actor.x = min(PLAYER_MAX_X, player.actor.x + PLAYER_SPEED)

    # spawn enemies
    spawn_timer_patrol += 1
    spawn_timer_bounce += 1

    if spawn_timer_patrol > 90:
        x0 = 900
        band_w = 120
        enemies_patrol.append(GroundPatrol(
            x=x0,
            xmin=x0 - band_w // 2,
            xmax=x0 + band_w // 2,
            speed=2.25
        ))
        spawn_timer_patrol = 0

    if spawn_timer_bounce > 150:
        x0 = 1020
        top_clearance = player.GROUND_Y - 160
        enemies_bounce.append(GroundBouncer(
            x=x0,
            ymin=top_clearance,
            ymax=EnemyBase.GROUND_Y,
            vy=1.5,
            top_hold_frames=80,
            bottom_hold_frames=30
        ))
        spawn_timer_bounce = 0

    # update enemies + scoring
    for e in enemies_patrol[:]:
        e.update()
        if e.actor.x < -60:
            enemies_patrol.remove(e)
            score += 1

    for f in enemies_bounce[:]:
        f.update()
        if f.actor.x < -60:
            enemies_bounce.remove(f)
            score += 1

    # hits
    if any(player.colliderect(e.actor) for e in enemies_patrol) or \
       any(player.colliderect(f.actor) for f in enemies_bounce):
        game_over = True
        if not played_hit_sfx:
            sfx('hit')
            played_hit_sfx = True

def draw():
    screen.clear()
    # lazy sky/ground
    screen.draw.filled_rect(Rect(0, 0, 800, 400), (163, 232, 254))
    screen.draw.filled_rect(Rect(0, 400, 800, 200), (88, 242, 152))

    if scene == "MENU":
        draw_menu()
        player.draw()
        return

    if scene == "WIN":
        screen.draw.text('YOU WIN!', center=(400, 260), color=(255, 255, 0), fontsize=64)
        screen.draw.text(f'Survived: {elapsed_frames // FPS}s   Score: {score}',
                         center=(400, 320), color=(255, 255, 255), fontsize=40)
        screen.draw.text('R: Replay   Esc: Menu',
                         center=(400, 380), color=(255, 255, 255), fontsize=32)
        return

    if game_over:
        screen.draw.text('Game Over', center=(400, 270), color=(255, 255, 255), fontsize=60)
        screen.draw.text(f'Score: {score}', center=(400, 330), color=(255, 255, 255), fontsize=60)
        screen.draw.text('R: Retry   Esc: Menu',
                         center=(400, 390), color=(255, 255, 255), fontsize=32)
    else:
        player.draw()
        for e in enemies_patrol:
            e.draw()
        for f in enemies_bounce:
            f.draw()

        screen.draw.text('Score: ' + str(score), (15, 10), color=(0, 0, 0), fontsize=30)
        screen.draw.text(f'Time: {elapsed_frames // FPS}s / {TARGET_TIME_S}s', (15, 44), color=(0, 0, 0), fontsize=26)
        screen.draw.text(f'Target Score: {TARGET_SCORE}', (15, 74), color=(0, 0, 0), fontsize=26)

def draw_menu():
    screen.draw.text("Ninja Runner", center=(WIDTH // 2, 120), fontsize=64, color=(20, 20, 20))
    for rect, label in [
        (btn_start, "Start Game"),
        (btn_sound, f"Music/Sound: {'On' if sound_enabled else 'Off'}"),
        (btn_exit,  "Exit"),
    ]:
        screen.draw.filled_rect(rect, (240, 240, 240))
        screen.draw.rect(rect, (30, 30, 30))
        screen.draw.text(label, center=rect.center, color=(10, 10, 10), fontsize=36)

# kick off menu music if allowed
if sound_enabled:
    play_menu()

pgzrun.go()
