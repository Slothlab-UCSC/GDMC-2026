import numpy as np
import math
import random

def makePaths(ground, road_spacing=20, road_width=10, plaza_size=3, plaza_cube_size=7):
    xlen = len(ground)
    ylen = len(ground[0])
    center_x = xlen // 2
    center_y = ylen // 2

    # Central plaza/cube
    half_cube = plaza_cube_size // 2
    for dx in range(-half_cube, half_cube + 1):
        for dy in range(-half_cube, half_cube + 1):
            for dz in range(0, plaza_cube_size):
                x, y = center_x + dx, center_y + dy
                if 0 <= x < xlen and 0 <= y < ylen:
                    ground[x][y][3] = 5  # center cube marker

    for x in range(xlen):
        for y in range(ylen):
            dx = abs(x - center_x)
            dy = abs(y - center_y)
            if (dx % road_spacing < road_width) and (dy % road_spacing < road_width):
                ground[x][y][3] = 1  # intersection
            elif (dx % road_spacing < road_width) or (dy % road_spacing < road_width):
                ground[x][y][3] = 3  # road

    # Random doors
    doors = []
    for _ in range(10):
        while True:
            x = random.randint(0, xlen - 1)
            y = random.randint(0, ylen - 1)
            if ground[x][y][3] == 3:
                #ground[x][y][3] = 2
                doors.append([x, y])
                break

    return doors, ground

def visualize(ground):
    with open("output.txt", "w+", encoding="utf-8") as f:
        for row in ground:
            for item in row:
                char = ""
                if item[3] == 0:
                    char = "▢ "
                elif item[3] == 1:
                    char = "▥ "
                elif item[3] == 2:
                    char = "▩ "
                elif item[3] == 3:
                    char = "◨ "
                elif item[3] == 5:
                    char = "■ "
                f.write(char)
            f.write("\n")

if __name__ == "__main__":
    ground = np.zeros((100, 100, 4)).astype(np.uint8)
    doors, ground = makePaths(ground)
    visualize(ground)