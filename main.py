import pygame as pg
import pygame.event

#init pygame
pg.init()
pg.display.set_mode((240,240))

#main loop
running = True
while running:
    pg.time.delay(60)

    for event in pygame.event.get():
        if event == pg.QUIT:
            running = False
pg.quit()
