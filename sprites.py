import pygame as pg
from pygame.sprite import Sprite
from settings import *
from utils import *

from random import randint

from os import path

# vector for collisions
vec = pg.math.Vector2
def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

def collide_with_walls(sprite, group, dir):
    # check for x collision
    if dir == "x":
        # checks to see if we've collided with hit_rects
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # actually checks if we are to the left or right of the wall
            if hits[0].rect.centerx > sprite.hit_rect.centerx:
                # reposition player/sprite to left of the wall
                sprite.pos.x = hits[0].rect.left - sprite.hit_rect.width / 2
            elif hits[0].rect.centerx < sprite.hit_rect.centerx:
                # reposition to right of the wall
                sprite.pos.x = hits[0].rect.right + sprite.hit_rect.width / 2
            sprite.vel.x = 0
            sprite.hit_rect.centerx = sprite.pos.x
    # check for y collision
    if dir == "y":
        # checks to see if we've collided with hit_rects
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            wall = hits[0]
            landed = False
            # actually checks if we are on top or bottom of the wall
            if wall.rect.centery > sprite.hit_rect.centery:
                # reposition player/sprite to top of the wall
                # or bottom if gravity is flipped
                sprite.pos.y = hits[0].rect.top - sprite.hit_rect.height / 2
                # cs50.ai showed a faster way to write a boolean if statement
                landed = (sprite.grav_dir == 1)
            elif wall.rect.centery < sprite.hit_rect.centery:
                # reposition to bottom of the wall
                # or top if gravity is flipped
                sprite.pos.y = hits[0].rect.bottom + sprite.hit_rect.height / 2
                landed = (sprite.grav_dir == -1)
            sprite.vel.y = 0
            sprite.hit_rect.centery = sprite.pos.y
            return landed
        return False

class Player(Sprite):
    def __init__(self, game, x, y):
        # properties of player
        # image, size, hitbox, position
        self.groups = game.all_sprites
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0, 0, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        # self.image.fill(WHITE)
        self.rect = self.image.get_rect()
        self.vel = vec(0,0)
        self.pos = vec(x*TILESIZE,y*TILESIZE)
        # cs50.ai showed me copy()
        # it lets each player have a new hitbox
        # allows for actual reset on death/spike collision
        # otherwise, the player juts gets stuck in a death loop because the hitbox never moves 
        self.hit_rect = PLAYER_HIT_RECT.copy()
        self.hit_rect.center = self.pos
        self.rect.center = self.hit_rect.center
        self.cofric = PLAYER_FRIC
        self.last_update = 0
        self.current_frame = 0
        self.coins = 0
        self.jumping = False
        self.has_jump = False
        self.has_dash = False
        self.dashing = False
        # ..._was_downs both hold the previous frame's key state
        # to let the powerup/gravity flip only fire once even if it's being held for multiple frames
        self.jump_was_down = False
        # lets the gravity change
        # 1 = normal gravity
        # -1 = flipped gravity
        self.grav_dir = 1
        self.flip_par = FLIPS_PER_LEVEL.get(self.game.next_level, DEFAULT_FLIPS)
        self.flips_left = self.flip_par
        self.flip_was_down = False


    def get_keys(self):
        # listen for events specific to keys
        # change velocity based on which key is pressed
        keys = pg.key.get_pressed()
        if keys[pg.K_LEFT] or keys[pg.K_a]:
            self.acc.x = -PLAYER_SPEED
        if keys[pg.K_RIGHT] or keys[pg.K_d]:
            self.acc.x = PLAYER_SPEED
        jump_down = keys[pg.K_UP] or keys[pg.K_w] or keys[pg.K_SPACE]
        # fresh_press makes sure holding jump while on the ground
        # doesn't make you use your double jump
        fresh_press = jump_down and not self.jump_was_down
        self.jump_was_down = jump_down
        if jump_down:
            jumped = self.jump()
            # checks if the player couldn't normal jump, if a jump button was pressed,
            # and if player has double jump, then lets the player try to double jump
            if not jumped and fresh_press and self.has_jump:
                self.double_jump()
        if keys[pg.K_x]:
            self.dash()
        # same logic, only fires once per press
        flip_down = keys[pg.K_c] or keys[pg.K_RSHIFT]
        if flip_down and not self.flip_was_down:
            self.grav_flip()
        self.flip_was_down = flip_down


    def jump(self):
        # checks if player is touching the wall
        # and that it's not already jumping
        # to then decrease player's y val, or jump
        self.rect.y += 2 * self.grav_dir
        hits = pg.sprite.spritecollide(self, self.game.all_walls, False)
        self.rect.y -= 2 * self.grav_dir
        # normal jump/when double jump isn't collected
        if hits and not self.jumping:
            self.game.jump_snd.play()
            # if gravity is flipped, jump goes the opposite way
            self.vel.y = -PLAYER_JUMP * self.grav_dir
            self.jumping = True
            return True
        return False

    def double_jump(self):
        self.game.jump_snd.play()
        # if gravity is flipped, still jumps away from the "ground"
        self.vel.y = -PLAYER_JUMP * 1.3 * self.grav_dir
        self.has_jump = False
    

    def dash(self):
        # checking if the dash powerup has been picked up
        # and if the player is moving
        # to then give the player a burst of speed on x axis
        if self.has_dash:
            if self.vel.x < 0:
                self.vel.x -= 25
                self.vel.y = 0
                self.dash_timer = Timer()
                self.dashing = True
            elif self.vel.x > 0:
                self.vel.x += 25
                self.vel.y = 0
                self.dash_timer = Timer()
                self.dashing = True
            else:
                print("You just wasted your dash.")
        self.has_dash = False

    def grav_flip(self):
        # only happens if you have flips left
        # subtracts a flip, flips gravity,
        # sets vertical velocity to 0 to make it smoother,
        # sets jumping to True so you can't jump while also flipping gravity
        if self.flips_left > 0:
            self.flips_left -= 1
            self.grav_dir *= -1
            self.vel.y = 0
            self.jumping = True

    def animate(self):
        now = pg.time.get_ticks()
        # waits 350 ms to show next frame/image
        if now - self.last_update > 350:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
        # sets image every frame for when gravity is flipped
        # lets the player's image flip instantly instead needing up to 350 ms
        self.image = self.idle_frames[self.current_frame]
        if self.grav_dir == -1:
            # only flips image vertically
            self.image = pg.transform.flip(self.image, False, True)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.rect.center = self.hit_rect.center

        
    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(0,0,TILESIZE,TILESIZE),
                            self.spritesheet.get_image(TILESIZE,0,TILESIZE,TILESIZE)]

    def update(self):
        # updates everything, letting you move
        # as well as show animations
        # updates score
        self.animate()
        # changes movement when gravity is flipped
        if self.dashing:
            self.acc = vec(0,0)
        else:
            self.acc = vec(0,PLAYER_GRAVITY * self.grav_dir)
        self.get_keys()
        self.acc.x += self.vel.x * PLAYER_FRIC
        self.acc.y += self.vel.y * PLAYER_AIR_FRIC
        self.vel += self.acc
        if self.vel.x < 0.5 and self.vel.x > -0.5:
            self.vel.x = 0
        # caps the player's velocity
        # multiplying by grav_dir lets it work when gravity is normal and flipped
        y_cap = PLAYER_TERMINAL_VEL_Y
        if self.vel.y * self.grav_dir > y_cap:
            self.vel.y = y_cap * self.grav_dir
        # exception for player's max horizontal velocity
        # only if they are dashing, which doubles the horizontal terminal velocity
        dash_cap = PLAYER_DASH_TERMINAL_VEL
        x_cap = PLAYER_TERMINAL_VEL_X
        if self.dashing:
            if self.dash_timer.get_delta() < 0.3:
                if self.vel.x < -dash_cap:
                    self.vel.x = -dash_cap
                if self.vel.x > dash_cap:
                    self.vel.x = dash_cap
            else:
                if self.vel.x < -x_cap:
                    self.vel.x = -x_cap
                if self.vel.x > x_cap:
                    self.vel.x = x_cap
                self.dashing = False
        else:
            if self.vel.x < -x_cap:
                self.vel.x = -x_cap
            if self.vel.x > x_cap:
                self.vel.x = x_cap
        self.pos += 0.5 * self.acc + self.vel
        hits_coin = pg.sprite.spritecollide(self, self.game.all_coins, True)
        # when the player collides with a coin, send out particles and increase coins
        if hits_coin:
            for i in range(10):
                Particle(self.game, hits_coin[0].x, hits_coin[0].y)
            self.coins += 1
            self.game.pickup_snd.play()
        hits_dash = pg.sprite.spritecollide(self, self.game.all_dashes, True)
        # when the player collides with the dash powerup,
        # set has_dash to true
        if hits_dash:
            self.has_dash = True
            self.game.pickup_snd.play()
        hits_jump = pg.sprite.spritecollide(self, self.game.all_jumps, True)
        # when player collides with the double jump,
        # set has_jump to true
        if hits_jump:
            self.has_jump = True
            self.game.pickup_snd.play()
        hits_spike = pg.sprite.spritecollide(self, self.game.all_spikes, False)
        # when the player touches a spike, it goes back to the spawn point
        if hits_spike:
            self.game.level_deaths += 1
            self.game.playing = False
            # skips the rest of update() since the level needs to be reset
            return
        hits_feather = pg.sprite.spritecollide(self, self.game.all_feathers, True)
        # grants an extra flip when the player collides with a feather powerup
        if hits_feather:
            self.flips_left += 1
            self.game.pickup_snd.play()
        hits_portal = pg.sprite.spritecollide(self, self.game.all_portals, False)
        # when the player touches a portal, it transfers to the next level
        # and saves stats
        if hits_portal:
            # doesn't give bonus for the select screen
            if self.game.next_level != "level_select.txt":
                self.game.complete_level(self.game.next_level)
            self.game.next_level = hits_portal[0].level
            self.game.playing = False
            return
        self.hit_rect.centerx = self.pos.x
        collide_with_walls(self, self.game.all_walls, "x")
        self.hit_rect.centery = self.pos.y
        hits_floor = collide_with_walls(self, self.game.all_walls, "y")
        if hits_floor:
            self.jumping = False
        self.rect.center = self.hit_rect.center


class Wall(Sprite):
    def __init__(self, game, x, y):
        # properties of walls
        # size, position, color/image
        self.groups = game.all_sprites, game.all_walls
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0, TILESIZE*2, TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(0,TILESIZE*2,TILESIZE,TILESIZE)]


class Spike(Sprite):
    def __init__(self, game, x, y):
        # properties of spikes
        # size, position, color/image
        self.groups = game.all_sprites, game.all_spikes
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(TILESIZE, TILESIZE*2, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(TILESIZE,TILESIZE*2,TILESIZE,TILESIZE)]


class Particle(Sprite):
    def __init__(self, game, x, y):
        # properties of particles
        # size, position, color/image
        self.groups = game.all_sprites, game.all_particles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.image = pg.Surface((TILESIZE/8, TILESIZE/8))
        self.image.fill(WHITE)
        # self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        # self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        # self.image = self.spritesheet.get_image(0, TILESIZE*2, TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x
        self.y = y
        self.speed = 25
        self.rect.x = self.x
        self.rect.y = self.y
        self.countdown = Timer()

    
    def update(self):
        self.rect.x += self.speed * randint(-5,5)
        self.rect.y += self.speed * randint(-5,5)
        if self.countdown.get_delta() > 1:
            self.kill()


class Coin(Sprite):
    def __init__(self, game, x, y):
        # properties of coins
        # size, position, color/image
        self.groups = game.all_sprites, game.all_coins, game.all_collectibles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0, TILESIZE*3, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(0,TILESIZE*3,TILESIZE,TILESIZE)]


class DashPowerup(Sprite):
    def __init__(self, game, x, y):
        # properties of dash powerup
        # size, position, color/image
        self.groups = game.all_sprites, game.all_dashes, game.all_collectibles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(TILESIZE, TILESIZE*3, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(TILESIZE,TILESIZE*3,TILESIZE,TILESIZE)]


class JumpPowerup(Sprite):
    def __init__(self, game, x, y):
        # properties of jump powerup
        # size, position, color/image
        self.groups = game.all_sprites, game.all_jumps, game.all_collectibles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0, TILESIZE*4, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(0,TILESIZE*4,TILESIZE,TILESIZE)]


class FeatherPowerup(Sprite):
    def __init__(self, game, x, y):
        # properties of feather/no gravity powerup
        # size, position, color/image
        self.groups = game.all_sprites, game.all_feathers, game.all_collectibles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(TILESIZE, TILESIZE*4, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(TILESIZE,TILESIZE*4,TILESIZE,TILESIZE)]


class Portal(Sprite):
    def __init__(self, game, x, y, level):
        # properties of portals
        # size, position, color/image
        self.groups = game.all_sprites, game.all_portals
        Sprite.__init__(self, self.groups)
        self.game = game
        self.level = level
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        # self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0, TILESIZE*5, TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.vx, self.vy = 0,0
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.rect.x = self.x
        self.rect.y = self.y


    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(0,TILESIZE*5,TILESIZE,TILESIZE)]


class Mob(Sprite):
    def __init__(self, game, x, y):
        # properties of mobs
        # size, color/image, position
        self.groups = game.all_sprites, game.all_mobs
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.load_images()
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0, 0, TILESIZE, TILESIZE)
        # self.image.fill(RED)
        self.rect = self.image.get_rect()
        self.speed = 100
        self.vel = vec(0,0)
        self.pos = vec(x*TILESIZE,y*TILESIZE)
        self.dir = "none"
        self.last_update = 0
        self.current_frame = 0
        self.hit_rect = MOB_HIT_RECT


    def animate(self):
        now = pg.time.get_ticks()
        # waits 350 ms to show next frame/image
        if now - self.last_update > 350:
            self.last_update = now
            self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
            bottom = self.rect.bottom
            self.image = self.idle_frames[self.current_frame]
            self.image.set_colorkey(BLACK)
            self.rect = self.image.get_rect()
            self.rect.bottom = bottom
    
    # used autocomplete by creating a chase method using pos vectors and obj as a parameter
    def chase(self, obj):
        if self.pos.x < obj.pos.x - 3:
            self.vel.x = self.speed
            self.dir = "right"
        elif self.pos.x > obj.pos.x + 3:
            self.vel.x = -self.speed
            self.dir = "left"
        else:
            self.vel.x = 0

        if self.pos.y < obj.pos.y - 3:
            self.vel.y = self.speed
        elif self.pos.y > obj.pos.y + 3:
            self.vel.y = -self.speed
        else:
            self.vel.y = 0

        
    def load_images(self):
        # cycles through images in the spritesheet to animate
        self.idle_frames = [self.spritesheet.get_image(0,TILESIZE,TILESIZE,TILESIZE),
                            self.spritesheet.get_image(TILESIZE,TILESIZE,TILESIZE,TILESIZE)]
    
    def update(self):
        # makes the mob move and animates it
        self.animate()
        if self.game.player:
            self.chase(self.game.player)
        self.rect.center = self.pos
        self.pos += self.vel * self.game.dt
        self.hit_rect.centerx = self.pos.x
        collide_with_walls(self, self.game.all_walls, "x")
        self.hit_rect.centery = self.pos.y
        collide_with_walls(self, self.game.all_walls, "y")
        self.rect.center = self.hit_rect.center