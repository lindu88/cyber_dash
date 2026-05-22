import os
import sys
import kismet_interface
import pygame as pg
import pygame.event
import log_screen
#init pygame
pg.init()
s = pg.display.set_mode((240,240))
clock = pygame.time.Clock()
#main log screen
log_screen = log_screen.DefaultScreen(s, os.getcwd()+"/assets"+"/cpunk.gif")
kismet_interface = kismet_interface.KismetWiFiTracker(host="http://127.0.0.1:2501", username="test", password="admin")
#main loop
running = True
while running:
    clock.tick(60)
    log_screen.render_gif(kismet_interface.update_top_ssids(),["verizon"])
    for event in pg.event.get():
        if event.type == pg.QUIT:
            running = False
pg.quit()
sys.exit()