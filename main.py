# this file was created by Dylan Kubota
# code inspired by game dev Chris Bradfield
# who was inspired by Notch

# import pygame and other files
import pygame as pg
from settings import *
from sprites import *
from utils import *
from math import floor
import json

'''
Data types: boolean, string, int, etc.

Input/events: keyboard, mouse, voice, power button,
eye tracking, camera, gyroscoping, electrostatic,
location, volume, mic, etc.

Process: cursor position, player position, score,
enemy position, aim in FPS, etc.

Output: graphics - things are drawn, sound - , etc.

First game idea: Trials - puzzle/platformer game with separate txt files for levels with different
objects as powerups to use strategically to reach the exit

GOALS: Reach the level exit

RULES: Powerups are single-use, can't leave boundaries of the level,
limited number of gravity flips

FEEDBACK: Coins/powerups make sounds when picked up,
powerups also make sounds when used

FREEDOM: Can move around the level, able to jump

MECHANICS: Player can move left, right, and jump
can use powerups picked up throughout the level,
can use the gravity flips provided


'''

# set properties, etc. for objects within Game
class Game:
    # initiate the game, characters, music, etc.
    def __init__(self):
        pg.init()
        pg.mixer.init()
        self.screen = pg.display.set_mode((WIDTH, HEIGHT))
        pg.display.set_caption(TITLE)
        self.running = True
        self.playing = True
        self.clock = pg.time.Clock()
        self.next_level = "level_select.txt"
        self.level_deaths = 0
        self.total_deaths = 0
        self.total_coins = 0
        self.total_score = 0
        self.high_scores = {}
        self.total_high = 0
        self.scores_file = path.join(path.dirname(__file__), "high_scores.json")
        self.load_scores()
    

    def load_scores(self):
        # cs50.ai helped me discover json as a better way to save score files
        # reads the json file for scores
        # or starts fresh if it doesn't already exist
        try:
            with open(self.scores_file) as f:
                data = json.load(f)
            self.high_scores = data.get("levels", {})
            self.total_high = data.get("total", 0)
        except (FileNotFoundError, json.JSONDecodeError):
            pass
    
    def save_scores(self):
        # saves the bests to the json file
        with open(self.scores_file, "w") as f:
            json.dump({"levels": self.high_scores, "total": self.total_high}, f)

    def level_score(self, with_bonus = False):
        # cs50.ai helped me with the parameter with_bonus = False
        # lets level score update live without adding the bonus until the end
        # scoring system
        # 100 per coin, -50 per death
        s = self.player.coins * 100 - self.level_deaths * 50
        # bonus only added when the level is completed since
        # level score is updated live, and you can't have bonuses for flips
        # unused when you might still use them
        if with_bonus:
            # bonus 50 per flip not used
            s += self.player.flips_left * 50
        # doesn't go negative
        return max(0, s)
    
    def complete_level(self, level):
        # what happens when the player exits a level through a portal
        # adds stats to the totals/saves new bests
        # adds bonus alongside the level score already
        final = self.level_score(with_bonus = True)
        self.total_score += final
        self.total_coins += self.player.coins
        self.total_deaths += self.level_deaths
        self.high_scores[level] = max(self.high_scores.get(level, 0), final)
        self.total_high = max(self.total_high, self.total_score)
        self.level_deaths = 0
        self.save_scores()

    # load data from  text files, images, audio, etc.
    def load_data(self, map):
        self.game_dir = path.dirname(__file__)
        self.img_dir = path.join(self.game_dir, "images")
        self.snd_dir = path.join(self.game_dir, "audio")
        self.pickup_snd = pg.mixer.Sound(path.join(self.snd_dir, "coin02.wav"))
        self.jump_snd = pg.mixer.Sound(path.join(self.snd_dir, "jump1.mp3"))
        # self.dash_snd = pg.mixer.Sound(path.join(self.snd_dir, ""))
        self.map = Map(path.join(self.game_dir, map))


    # makes player, walls, coins, etc.
    def new(self):
        # loads the next level that is set by the player touching/entering a portal
        self.load_data(self.next_level)
        self.all_sprites = pg.sprite.Group()
        self.all_walls = pg.sprite.Group()
        self.all_mobs = pg.sprite.Group()
        self.all_coins = pg.sprite.Group()
        self.all_spikes = pg.sprite.Group()
        self.all_particles = pg.sprite.Group()
        self.all_collectibles = pg.sprite.Group()
        self.all_jumps = pg.sprite.Group()
        self.all_dashes = pg.sprite.Group()
        self.all_feathers = pg.sprite.Group()
        self.all_portals = pg.sprite.Group()


        # instantiates entities based on the level map
        for row, tiles in enumerate(self.map.data):
            for col, tile, in enumerate(tiles):
                # walls
                if tile == "W":
                    Wall(self, col, row)
                
                # mobs
                # if tile == "M":
                #     Mob(self, col, row)
        
                # coins
                if tile == "C":
                    Coin(self, col, row)

                # spikes
                if tile == "S":
                    Spike(self, col, row)
        
                # double jumps
                if tile == "J":
                    JumpPowerup(self, col, row)
        
                # dashes
                if tile == "D":
                    DashPowerup(self, col, row)

                # feathers
                if tile == "F":
                    FeatherPowerup(self, col, row)

                # portal
                # the dict LEVELS lets the portal lead to the correct next level based on
                # whatever is currently loaded, faciliated by the dict
                if tile in LEVELS:
                    Portal(self, col, row, LEVELS[tile])

        # player
        for row, tiles in enumerate(self.map.data):
            for col, tile, in enumerate(tiles):
                if tile == "P":
                    self.player = Player(self, col, row)
        # plays background music
        if not pg.mixer.music.get_busy():
            # cs50.ai helped me with this
            # get_busy() checks if the music is currently playing
            # stops the music resetting when you die/go through a portal
            pg.mixer.music.load(path.join(self.snd_dir, "see_me_again_instrumental.mp3"))
            pg.mixer.music.play(loops=-1)


    # runs the game
    def run(self):
        self.playing = True
        while self.playing:
            self.dt = self.clock.tick(FPS)/1000
            self.events()
            self.update()
            self.draw()

    # inputs and happenings after game is closed
    # saves stats
    def events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                live_total = self.total_score + self.level_score()
                self.total_high = max(self.total_high, live_total)
                self.save_scores()
                if self.playing:
                    self.playing = False
                self.running = False
    
    # function to put text on the screen like score or fps
    def draw_text(self, text, size, color, x, y):
        font_name = pg.font.match_font("Baskerville Old Face")
        font = pg.font.Font(font_name, size)
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        text_rect.midtop = (x,y)
        self.screen.blit(text_surface, text_rect)
    
    # animations and score update
    def update(self):
        self.all_sprites.update()
        self.score = self.level_score()

    # puts stuff on the screen
    def draw(self):
        # order matters: the first things are on the bottom because they are drawn "first"
        # the last lines are on top
        self.screen.fill(TAN)

        if self.next_level == "level_select.txt":
            # draws the pointer to start when on level_select
            self.draw_text("Start", 24, WHITE, 625, HEIGHT/2 - 60)
            self.draw_text("|", 18, WHITE, 625, HEIGHT/2 - 34)
            self.draw_text("\/", 18, WHITE, 625, HEIGHT/2 - 20)

            self.all_sprites.draw(self.screen)
            pg.display.flip()
            # skips the rest of draw()
            return

        elif self.next_level == END_LEVEL:
            # draws the totals when on END_LEVEL
            mid = WIDTH/2
            v_mid = HEIGHT/2
            row = [v_mid - 160, v_mid - 90, v_mid - 40, v_mid + 10, v_mid + 60, v_mid + 110]

            self.draw_text("Your totals:", 36, WHITE, mid, row[0])
            self.draw_text("Score: " + str(self.total_score), 24, WHITE, mid, row[1])
            self.draw_text("Best total score: " + str(self.total_high), 24, WHITE, mid, row[2])
            self.draw_text("Deaths: " + str(self.total_deaths), 24, WHITE, mid, row[3])
            self.draw_text("Coins: " + str(self.total_coins), 24, WHITE, mid, row[4])
            self.draw_text("FPS: " + str(floor(1/self.dt)), 24, WHITE, mid, row[5])

            self.all_sprites.draw(self.screen)
            pg.display.flip()
            # skips the rest of draw()
            return
        
        elif self.next_level == "level1.txt":
            self.draw_text("Try pressing jump in the air", 18, WHITE, WIDTH/4, HEIGHT/3)
            self.draw_text(" after collecting that red thing...", 18, WHITE, WIDTH/4, HEIGHT/3 + 20)
            self.draw_text("Hmm I wonder what c does...", 18, WHITE, WIDTH * (3/4), HEIGHT/3)
        
        elif self.next_level == "level2.txt":
            self.draw_text("Try pressing x", 18, WHITE, WIDTH/4, HEIGHT/3)
            self.draw_text(" after collecting that blue thing...", 18, WHITE, WIDTH/4, HEIGHT/3 + 20)


        self.all_sprites.draw(self.screen)

        # normal level HUD
        p = self.player
        row = [40, 70, 100, 130, 160]
        left = 170
        mid = WIDTH/2
        right = WIDTH - 140

        # left of screen - powerups and FPS
        self.draw_text("Have Dash: " + str(p.has_dash), 24, WHITE, left, row[0])
        self.draw_text("Have double jump: " + str(p.has_jump), 24, WHITE, left, row[1])
        self.draw_text("Flips left: " + str(p.flips_left), 24, WHITE, left, row[2])
        self.draw_text("FPS: " + str(floor(1/self.dt)), 24, WHITE, left, row[3])

        # middle of screen - level specific stats
        self.draw_text("Level:", 24, WHITE, mid, row[0])
        self.draw_text("Score: " + str(self.score), 24, WHITE, mid, row[1])
        self.draw_text("Best: " + str(self.high_scores.get(self.next_level, 0)), 24, WHITE, mid, row[2])
        self.draw_text("Deaths: " + str(self.level_deaths), 24, WHITE, mid, row[3])
        self.draw_text("Coins: " + str(p.coins), 24, WHITE, mid, row[4])

        # right side of screen - total stats
        live_total = self.total_score + self.level_score()
        self.draw_text("Total:", 24, WHITE, right, row[0])
        self.draw_text("Score: " + str(live_total), 24, WHITE, right, row[1])
        self.draw_text("Best: " + str(max(self.total_high, live_total)), 24, WHITE, right, row[2])
        self.draw_text("Deaths: " + str(self.total_deaths + self.level_deaths), 24, WHITE, right, row[3])
        self.draw_text("Coins: " + str(self.total_coins + p.coins), 24, WHITE, right, row[4])

        pg.display.flip()


# makes it so that the game only runs in this file
if __name__ == "__main__":
    g = Game()

    # keeps the game running instead of instantly crashing
    while g.running:
        g.new()
        g.run()