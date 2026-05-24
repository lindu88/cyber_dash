import math

import numpy as np
import pygame


class radar:
    def __init__(self, surface, size, zoom, user_icon):
        self.surface = surface
        self.user_icon = user_icon
        self.size = size
        self.zoom = zoom
    def draw_radar(self, center, user_loc, user_dir_vec, plane_cords):
        ################################################################
        def get_rotation_matrix(angle_degrees):
            rad = math.radians(angle_degrees)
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
        mask = pygame.Surface((self.size,self.size), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (self.size/2, self.size/2), self.size/2)
        map_r = [[0 for _ in range(self.size)] for _ in range(self.size)]#2d array for map

        #draw user in middle
        map_r[0][0] = 1

        #draw plane coords at (x - userloc.x, y - userloc.y)
        x_u,y_u = user_loc
        for (x,y) in plane_cords:
            plane_x = (x - x_u) / self.zoom
            plane_y = (y - y_u) / self.zoom

            # rotate by -angle on dir vec
            ang = math.atan(user_dir_vec[0] / user_dir_vec[1])

            plane_x_f, plane_y_f = mar([plane_x, plane_y], ang)

            #skip out of bounds
            if np.abs(plane_x_f) > self.size or np.abs(plane_y_f) > self.size:
                continue
            map_r[int(plane_x_f)][int(plane_y_f)] = 2

        #draw map -- might be backwards
        for x,row in enumerate(map_r):
            for y,_ in enumerate(row):
                pygame.draw.circle(frame_surface, (100, 255, 255, 255), (x, y), 20)

        mask.blit(frame_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        #self.surface.fill((0, 0, 0))
        self.surface.blit(mask, center)