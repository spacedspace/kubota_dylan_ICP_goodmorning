import pygame as pg

WIDTH = 1024
HEIGHT = 768
TITLE =  "Trials"
TILESIZE = 32
FPS = 30
END_LEVEL = "end.txt"
# dict for all levels corresponding to a portal (cs50.ai helped me)
LEVELS = {"1": "level1.txt", "2": "level2.txt", "3": "level3.txt", "4": "level4.txt", "5": "level5.txt", "6": "level6.txt",
 "7": "level7.txt", "8": "level8.txt", "9": END_LEVEL}
# same dict structure attributing a number of flips to a level
FLIPS_PER_LEVEL = {"level1.txt": 1, "level2.txt": 1, "level3.txt": 1}
DEFAULT_FLIPS = 3

# colors
WHITE = (255, 255, 255)
GREEN = (144, 238, 144)
DARK_GREEN = (46, 96, 33)
RED = (255, 0, 0)
PURPLE = (82, 14, 125)
TAN = (210, 180, 140)
BLACK = (0, 0, 0)
YELLOW = (255, 255, 0)


# player settings
PLAYER_SPEED = 5
PLAYER_TERMINAL_VEL_X = 15
PLAYER_TERMINAL_VEL_Y = PLAYER_TERMINAL_VEL_X + 5
PLAYER_DASH_TERMINAL_VEL = PLAYER_TERMINAL_VEL_X * 3
PLAYER_HIT_RECT = pg.Rect(0,0, TILESIZE - 5, TILESIZE - 5)
PLAYER_JUMP = 50
PLAYER_GRAVITY = 5
PLAYER_AIR_FRIC = -0.12
PLAYER_FRIC = PLAYER_AIR_FRIC * 2

# mob settings
MOB_HIT_RECT = pg.Rect(0,0, TILESIZE - 5, TILESIZE - 5)