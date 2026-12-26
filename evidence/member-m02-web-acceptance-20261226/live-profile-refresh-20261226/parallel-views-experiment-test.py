"""Bounded independent-view inference preserves single-image embeddings."""

from threading import Barrier, Event
import time

import numpy as np
from PIL import Image
import pytest

from src.services import rice_semantics as rs


class Session:
    def __init__(self, barrier=None, invalid=False, stop=None):
        self.barrier = barrier
        self.invalid = invalid
        self.stop = stop

    def run(self, outputs, inputs):
        assert outputs == ["pooler_output"]
        pixels = inputs["pixel_values"]
        assert pixels.shape == (1, 3, 224, 224)
        if self.barrier:
            self.barrier.wait(timeout=5)
        if self.stop:
            self.stop.set()
        values = np.zeros((1, 768), dtype=np.float32)
        if not self.invalid:
            values[0, :3] = pixels.mean(axis=(0, 2, 3)) + 2
        return [values]


def test_views_match_single_image_calls_and_run_independently(monkeypatch):
    images = [Image.new("RGB", (320, 320), color) for color in ("red", "blue")]
    monkeypatch.setattr(rs, "_load", lambda: (Session(), None))
    expected = [rs.embed(image) for image in images]
    session = Session(barrier=Barrier(2))
    monkeypatch.setattr(rs, "_load", lambda: (session, None))
    actual = rs.embed_views(images)
    assert len(actual) == len(expected)
    for a, b in zip(actual, expected):
        np.testing.assert_array_equal(a, b)


def test_cancelled_or_expired_views_do_not_load_model(monkeypatch):
    def unexpected():
        pytest.fail("model loaded after cancellation")

    monkeypatch.setattr(rs, "_load", unexpected)
    stop = Event()
    stop.set()
    images = [Image.new("RGB", (320, 320))]
    assert rs.embed_views(images, stop=stop) is None
    assert rs.embed_views(images, deadline=time.monotonic() - 1) is None
    assert rs.embed_views([]) is None


def test_invalid_or_cancelled_view_withholds_all_results(monkeypatch):
    images = [Image.new("RGB", (320, 320)) for _ in range(2)]
    monkeypatch.setattr(rs, "_load", lambda: (Session(invalid=True), None))
    assert rs.embed_views(images) is None
    stop = Event()
    monkeypatch.setattr(rs, "_load", lambda: (Session(stop=stop), None))
    assert rs.embed_views(images, stop=stop) is None
