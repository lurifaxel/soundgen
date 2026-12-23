"""The geometry that turns face points in an image into ear positions. No camera or image needed."""

from __future__ import annotations

import numpy as np
import pytest

from noise_cancelling.see import face
from noise_cancelling.see.calibrate import calibrate, distance_to_eyes
from noise_cancelling.see.camera import Camera, Mount
from noise_cancelling.see.pose import FACING_THE_CAMERA, Viewer, find_ears
from noise_cancelling.see.track import as_record, since_start, track
from noise_cancelling.simulate_tracking import Spread, error_budget


def seen(viewer: Viewer, ears_middle: tuple, turn_deg: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Pixels of the model face with its ears around `ears_middle`, and where those ears are."""
    angle = np.radians(turn_deg)
    turn = np.array([[np.cos(angle), -np.sin(angle), 0], [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
    into_mac = turn @ Mount(90.0).axes() @ FACING_THE_CAMERA
    ears = face.EARS * viewer.face_scale

    def to_mac(points):
        return (points - ears.mean(axis=0)) @ into_mac.T + ears_middle

    points = to_mac(face.POINTS * viewer.face_scale)
    return viewer.camera.pixels(viewer.mount.to_camera(points)), to_mac(ears)


def test_the_camera_faces_the_listener_and_is_not_mirrored():
    mount = Mount(90.0)
    camera = Camera()
    ahead, to_the_right = mount.to_camera(np.array([[0.0, -0.5, 0.2], [0.1, -0.5, 0.2]]))

    assert ahead[2] > 0.5  # in front of the camera
    # The listener's right is on the left of an unmirrored image.
    assert camera.pixels(to_the_right[None])[0, 0] < camera.pixels(ahead[None])[0, 0]


@pytest.mark.parametrize("turn_deg", [-30.0, 0.0, 25.0])
def test_a_known_face_gives_back_its_ears(turn_deg):
    viewer = Viewer()
    pixels, truth = seen(viewer, (0.12, -0.6, 0.32), turn_deg)

    ears = find_ears(pixels, viewer)

    assert np.array([ears.left, ears.right]) == pytest.approx(truth, abs=1e-4)
    assert ears.turn_deg() == pytest.approx(turn_deg, abs=0.1)
    assert ears.center() == pytest.approx((0.12, -0.6, 0.32), abs=1e-4)


def test_left_ear_is_left():
    viewer = Viewer()
    ears = find_ears(seen(viewer, (0.0, -0.55, 0.3))[0], viewer)

    assert ears.left[0] < 0 < ears.right[0]


def test_one_measured_distance_settles_the_face_size():
    person = Viewer(face_scale=1.08)
    pixels, truth = seen(person, (0.0, -0.55, 0.3))

    viewer = calibrate(pixels, Viewer(), distance_m=distance_to_eyes(pixels, person))

    assert viewer.face_scale == pytest.approx(1.08, abs=0.002)
    assert find_ears(pixels, viewer).center() == pytest.approx(truth.mean(axis=0), abs=0.002)
    assert np.linalg.norm(find_ears(pixels, Viewer()).center() - truth.mean(axis=0)) > 0.03


def test_pupil_distance_and_measured_distance_also_settle_the_field_of_view():
    person = Viewer(camera=Camera(focal_px=1100.0), face_scale=0.93)
    pixels, _ = seen(person, (0.0, -0.55, 0.3))

    viewer = calibrate(pixels, Viewer(), face.eye_distance(face.POINTS) * 0.93, distance_to_eyes(pixels, person))

    assert viewer.face_scale == pytest.approx(0.93)
    assert viewer.camera.focal_px == pytest.approx(1100.0, rel=0.01)


def test_with_nothing_unknown_the_simulated_error_is_nil():
    nothing_unknown = Spread(0.0, 0.0, (0.0, 0.0, 0.0), 0.0, 0.0, 0.0, 0.0)

    results = error_budget(3, nothing_unknown)

    assert max(r["nine_in_ten_cm"] for r in results if not r["lid_angle_known"]) < 0.2


def test_tracking_learns_the_face_from_the_first_frames_and_reports_every_frame():
    person = Viewer(face_scale=1.08)
    pixels, truth = seen(person, (0.0, -0.55, 0.3))
    frames = [(i / 30, None if i == 3 else pixels) for i in range(20)]

    sightings = list(track(frames, Viewer(), distance_m=distance_to_eyes(pixels, person)))

    assert [s.time_sec for s in sightings] == [t for t, _ in frames]
    assert as_record(sightings[0]) == {"time_sec": 0.0, "face": True, "calibrating": True}
    assert as_record(sightings[3]) == {"time_sec": 0.1, "face": False}
    assert sightings[-1].ears.center() == pytest.approx(truth.mean(axis=0), abs=0.002)


def test_each_frame_is_reported_before_the_next_is_read_even_with_no_face():
    read = []

    def frames():
        for i in range(1000):
            read.append(i)
            yield i / 30, None

    next(since_start(track(frames(), Viewer())))

    assert read == [0]


def test_points_that_are_not_a_face_are_reported_as_no_face():
    scrambled = seen(Viewer(), (0.0, -0.55, 0.3))[0][::-1]

    (sighting,) = track([(0.0, scrambled)], Viewer())

    assert sighting.ears is None


def test_calibration_without_a_face_says_so():
    with pytest.raises(ValueError, match="calibration needs"):
        list(track([(0.0, None)], Viewer(), distance_m=0.7))


def test_movement_is_counted_from_where_the_ears_started_even_for_an_unknown_face():
    person = Viewer(face_scale=1.08)
    still, start_truth = seen(person, (0.0, -0.55, 0.3))
    shifted, truth = seen(person, (0.08, -0.55, 0.3))
    frames = [(i / 30, still if i < 20 else shifted) for i in range(25)]

    moved = [as_record(s, m) for s, m in since_start(track(frames, Viewer()))]

    assert len(moved) == 25
    assert "moved_left" not in moved[13]  # the start is not found yet
    assert moved[14]["moved_left"] == pytest.approx((0.0, 0.0, 0.0), abs=1e-4)
    place_error = np.linalg.norm(moved[-1]["left"] - truth[0])
    movement_error = np.linalg.norm(moved[-1]["moved_left"] - (truth[0] - start_truth[0]))
    assert movement_error < 0.015 < 0.03 < place_error


def test_a_video_too_short_for_a_start_still_reports_its_frames():
    pixels, _ = seen(Viewer(), (0.0, -0.55, 0.3))

    reported = list(since_start(track([(0.0, pixels)], Viewer())))

    assert len(reported) == 1
    assert reported[0][1] is None
