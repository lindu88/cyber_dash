import os
import sys
import kismet_interface
import pygame as pg
import pygame.event
import log_screen
import plane_radar

#init pygame
pg.init()
s = pg.display.set_mode((480,800))
clock = pygame.time.Clock()
#main log screen
log_screen = log_screen.DefaultScreen(s, os.getcwd()+"/assets"+"/cpunk.gif")

radar = plane_radar.radar(s, 480, 1, os.getcwd()+"/assets"+"/200w.gif", os.getcwd()+"/assets"+"/sky.gif")

kismet_interface = kismet_interface.KismetWiFiTracker(host="http://127.0.0.1:2501", username="test", password="admin")
#main loop
running = True
current_screen = "ls"
while running:
    clock.tick(60)
    if current_screen == "ls":
        s.fill((0, 0, 0))
        log_screen.render_gif((0,560), kismet_interface.mock_update_ssids(),["5"])
        ul, dv, pl = kismet_interface.mock_adsb()
        radar.draw_radar((0,0),ul, dv, pl)
        pygame.display.flip()
    for event in pg.event.get():
        if event.type == pg.QUIT:
            running = False
pg.quit()
sys.exit()