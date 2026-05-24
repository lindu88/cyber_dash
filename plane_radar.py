import math

import numpy as np
from pygame import pygame


class radar:
    def __init__(self, surface, size, zoom, user_icon):
        self.surface = surface
        self.user_icon = user_icon
        self.size = size
        self.zoom = zoom
    def draw_radar(self, user_loc, user_dir_vec, plane_cords):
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
            rows_a = len(V)
            cols_a = len(V[0])
            cols_b = len(V[0])

            result = [[0 for _ in range(cols_b)] for _ in range(rows_a)]

            for i in range(rows_a):
                for j in range(cols_b):
                    for k in range(cols_a):
                        result[i][j] += V[i][k] * B[k][j]

            return result[0], result[1]
        #########################################################################

        mask = pygame.Surface((self.size,self.size), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (self.size/2, self.size/2), self.size/2)

        map_r = [[0 for _ in range(self.size)] for _ in range(self.size)]#2d array for map

        #draw user in middle
        map_r[0][0] = 1

        #draw plane coords at (x - userloc.x, y - userloc.y)
        x_u,y_u = user_loc
        for (x,y) in plane_cords:
            plane_x = x - x_u
            plane_y = y - y_u

            # rotate by -angle on dir vec
            ang = math.atan(y_u / x_u)

            plane_x_f, plane_y_f = mar([plane_x, plane_y], ang)

            map_r[plane_x_f][plane_y_f] = 2
        #draw map
