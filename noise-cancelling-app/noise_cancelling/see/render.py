"""Draw a made-up face at a known place, to test the whole chain from image to ear positions.

The shape is MediaPipe's canonical face mesh, read from the model file, and the colours are
painted here, so no photograph of a person is involved. It is a plain, smooth face without ears,
hair or glasses, which is easier to find than a real one in a real room.
"""

from __future__ import annotations

import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from noise_cancelling.see import face
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.pose import FACING_THE_CAMERA

MESH_FILE = "geometry_pipeline_metadata_landmarks.binarypb"
SKIN = np.array((205, 160, 130))
LIGHT = np.array((0.3, 0.5, 0.8)) / np.linalg.norm((0.3, 0.5, 0.8))  # in face axes

# Outlines of the features, as vertex numbers of the mesh.
EYES = ((33, 160, 158, 133, 153, 144), (362, 385, 387, 263, 373, 380))
IRISES = ((159, 145, 33, 133), (386, 374, 362, 263))  # top, bottom, corners
BROWS = ((70, 63, 105, 66, 107, 55, 65, 52, 53, 46), (300, 293, 334, 296, 336, 285, 295, 282, 283, 276))
LIPS = (61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146)
MOUTH = (78, 82, 13, 312, 308, 317, 14, 87)
NOSTRILS = ((98, 97, 99), (327, 326, 328))


@dataclass(frozen=True)
class Mesh:
    vertices: np.ndarray  # metres, face axes
    triangles: np.ndarray


def load_mesh(model_path: Path) -> Mesh:
    data = zipfile.ZipFile(model_path).read(MESH_FILE)
    mesh = next(value for field, value in _fields(data) if field == 1 and isinstance(value, bytes))
    values = list(_fields(mesh))
    vertices = np.array([struct.unpack("<f", v)[0] for f, v in values if f == 3]).reshape(-1, 5)
    triangles = np.array([v for f, v in values if f == 4]).reshape(-1, 3)
    return Mesh(vertices[:, :3] / 100.0, triangles)


def draw(mesh: Mesh, turn: np.ndarray, ears_middle: np.ndarray, camera: Camera, mount: Mount) -> tuple[np.ndarray,
                                                                                                      np.ndarray]:
    """An RGB frame, and where the ears truly are in the Mac frame (left, then right).

    `turn` is applied, in Mac axes, to a head that faces the screen.
    """
    into_mac = turn @ Mount(90.0).axes() @ FACING_THE_CAMERA

    def to_mac(points: np.ndarray) -> np.ndarray:
        return (points - face.EARS.mean(axis=0)) @ into_mac.T + ears_middle

    seen = mount.to_camera(to_mac(mesh.vertices))
    pixels = camera.pixels(seen).round().astype(np.int32)
    frame = np.full((camera.height, camera.width, 3), (90, 100, 110), np.uint8)
    _draw_skin(frame, mesh, pixels, seen[:, 2])
    _draw_features(frame, pixels)
    return cv2.GaussianBlur(frame, (3, 3), 0), to_mac(face.EARS)


def _draw_skin(frame: np.ndarray, mesh: Mesh, pixels: np.ndarray, depth: np.ndarray) -> None:
    corners = mesh.vertices[mesh.triangles]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    normals *= np.sign(np.sum(normals * (corners.mean(axis=1) + (0.0, 0.0, 0.05)), axis=1, keepdims=True))
    shade = 0.45 + 0.6 * np.clip(normals @ LIGHT, 0.0, 1.0)
    for i in np.argsort(-depth[mesh.triangles].mean(axis=1)):  # far ones first
        colour = tuple(int(c) for c in np.clip(SKIN * shade[i], 0, 255))
        cv2.fillConvexPoly(frame, pixels[mesh.triangles[i]], colour)


def _draw_features(frame: np.ndarray, pixels: np.ndarray) -> None:
    def fill(indices, colour):
        cv2.fillPoly(frame, [pixels[list(indices)]], colour, cv2.LINE_AA)

    for brow in BROWS:
        fill(brow, (80, 55, 40))
    for eye, (top, bottom, outer, inner) in zip(EYES, IRISES, strict=True):
        fill(eye, (235, 232, 228))
        centre = pixels[[top, bottom, outer, inner]].mean(axis=0).astype(int)
        radius = max(int(np.linalg.norm(pixels[outer] - pixels[inner]) * 0.2), 2)
        cv2.circle(frame, centre.tolist(), radius, (70, 50, 40), -1, cv2.LINE_AA)
        cv2.circle(frame, centre.tolist(), max(radius // 2, 1), (15, 10, 10), -1, cv2.LINE_AA)
        cv2.polylines(frame, [pixels[list(eye[:4])]], False, (60, 40, 35), 2, cv2.LINE_AA)
    fill(LIPS, (170, 90, 90))
    fill(MOUTH, (90, 45, 45))
    for nostril in NOSTRILS:
        fill(nostril, (110, 70, 60))


def _fields(data: bytes):
    """The fields of a protocol buffer message: number, and an int or the raw bytes."""
    at = 0

    def number() -> int:
        nonlocal at
        value = shift = 0
        while True:
            byte = data[at]
            at += 1
            value |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                return value

    while at < len(data):
        key = number()
        field, kind = key >> 3, key & 7
        if kind == 0:
            yield field, number()
            continue
        length = number() if kind == 2 else (4 if kind == 5 else 8)
        yield field, data[at : at + length]
        at += length
