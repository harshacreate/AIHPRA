"""Render the static artwork for clients without WebGL. Uses NumPy and Pillow."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def normalize(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def spine(t):
    r = 1.02 + 0.41 * np.cos(3 * t)
    return np.stack(
        [r * np.cos(2 * t), r * np.sin(2 * t), 0.73 * np.sin(3 * t)], axis=-1
    )


t = np.linspace(0, 2 * np.pi, 661)[:, None]
a = np.linspace(0, 2 * np.pi, 41)[None, :]
p = spine(t)
tangent = normalize(spine(t + 0.001) - spine(t - 0.001))
u = normalize(np.cross(tangent, [0, 0, 1]))
v = np.cross(tangent, u)
n = u * np.cos(a)[..., None] + v * np.sin(a)[..., None]
points = p + n * (0.307 + 0.014 * np.cos(t * 110 + a))[..., None]


def rotate(axis, angle):
    c, s = np.cos(angle), np.sin(angle)
    return [
        np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
        np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
        np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]),
    ][axis]


matrix = rotate(2, 0.40) @ rotate(1, 0.31) @ rotate(0, -0.8)
points = points @ matrix.T
n = n @ matrix.T
light = np.maximum(0, n @ normalize(np.array([-0.5, 0.9, 0.75])))
shine = np.maximum(0, n @ normalize(np.array([-0.35, 0.57, 0.91]))) ** 15
second = np.maximum(0, n @ normalize(np.array([0.75, -0.25, 0.8]))) ** 10
ribs = 0.5 + 0.5 * np.cos(t * 110 + a)
base = (
    np.array([0.115, 0.070, 0.27])
    + (np.array([0.64, 0.51, 0.94]) - np.array([0.115, 0.070, 0.27])) * light[..., None]
)
cols = (
    base * (0.70 + 0.30 * ribs)[..., None]
    + np.array([0.56, 0.47, 0.52]) * (shine * ribs)[..., None]
    + np.array([0.22, 0.32, 0.41]) * second[..., None]
    + np.array([0.22, 0.17, 0.39]) * ((1 - abs(n[:, :, 2])) ** 2.4)[..., None]
)
cols = np.clip(cols * 255, 0, 255).astype(int)
size = 1024
xy = points[:, :, :2] / (4.9 - points[:, :, 2:]) * size * 1.46
xy[:, :, 0] += size / 2
xy[:, :, 1] = size / 2 - xy[:, :, 1]
img = Image.new("RGBA", (size, size))
draw = ImageDraw.Draw(img)
depth = points[:-1, :-1, 2] + points[1:, 1:, 2]
for q in np.argsort(depth, axis=None):
    i, j = np.unravel_index(q, depth.shape)
    draw.polygon(
        [
            tuple(xy[i, j]),
            tuple(xy[i + 1, j]),
            tuple(xy[i + 1, j + 1]),
            tuple(xy[i, j + 1]),
        ],
        fill=tuple(cols[i, j]),
    )
img.resize((720, 720), Image.Resampling.LANCZOS).save(
    Path(__file__).resolve().parents[1] / "site/sculpture.png", optimize=True
)
