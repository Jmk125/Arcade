"""Wing hardpoints in the same roll, pitch, yaw order as view.draw_model."""
import math


def muzzle_offset(side, roll, yaw, pitch):
    u = side * math.cos(roll)
    h = -side * math.sin(roll)
    v = h * math.cos(pitch) + 2 * math.sin(pitch)
    f = 2 * math.cos(pitch) - h * math.sin(pitch)
    return u * math.cos(yaw) + f * math.sin(yaw), v, f * math.cos(yaw) - u * math.sin(yaw)
