import math
import numpy as np
import pygame
import gif_pygame as gpg


class radar:
    def __init__(self, surface, size, zoom, user_icon_path, gif_path):
        self.surface = surface
        self.user_icon = gpg.load(user_icon_path)
        self.size = size
        self.zoom = zoom
        self.gif = gpg.load(gif_path)

    def draw_radar(self, center, user_loc, user_dir_vec, plane_cords):
        ################################################################
        def get_rotation_matrix(rad):
            cos_theta = math.cos(rad)
            sin_theta = math.sin(rad)

            return [
                [cos_theta, -sin_theta],
                [sin_theta, cos_theta]
            ]

        #should change to non loop form but this is ok for now. only 2d vecs thats why
        def mar(V, angle_degrees):
            B = get_rotation_matrix(angle_degrees)
            return B[0][0] * V[0] + B[0][1] * V[1], B[1][0] * V[0] + B[1][1] * V[1]
        #########################################################################
        frame_surface = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        self.gif.render(frame_surface, (0,0))
        self.user_icon.render(frame_surface, (self.size//2,self.size//2))
        mask = pygame.Surface((self.size,self.size), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (self.size/2, self.size/2), self.size/2)
        map_r = [[0 for _ in range(self.size)] for _ in range(self.size)]#2d array for map

        #draw plane coords at (x - userloc.x, y - userloc.y)
        x_u,y_u = user_loc
        for (x,y) in plane_cords:
            plane_x = (x - x_u) / self.zoom
            plane_y = (y - y_u) / self.zoom

            # rotate by -angle on dir vec
            udv_x = user_dir_vec[0]
            udv_y = user_dir_vec[1]
            north_x = 0
            north_y = 1
            north_mag = 1
            udv_mag = np.sqrt(udv_x**2 + udv_y**2)

            print(udv_y / udv_mag)

            ang = math.acos( udv_y / udv_mag)

            plane_x_f, plane_y_f = mar([plane_x, plane_y], ang)


            #skip out of bounds
            if np.abs(plane_x_f) > self.size or np.abs(plane_y_f) > self.size:
                continue
            print(plane_x, plane_y, plane_x_f, plane_y_f)

            map_r[int(plane_x_f)][int(plane_y_f)] = 2

        #draw map -- might be backwards
        for x,row in enumerate(map_r):
            for y,_ in enumerate(row):
                if map_r[x][y] == 2:
                    print(f"dd{x},{y}")
                    pygame.draw.circle(frame_surface, (100, 255, 255, 255), (x, y), 20)

        mask.blit(frame_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        self.surface.blit(mask, center)