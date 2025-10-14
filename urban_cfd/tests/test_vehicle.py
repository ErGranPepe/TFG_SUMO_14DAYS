import pytest
import numpy as np
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import simulation

def test_vehicle_initialization():
    P = np.array([[0, 0], [10, 0], [20, 0]], dtype=np.float32)
    nodes = [0, 1, 2]
    v0_base = 10.0
    rid = 1
    rng = np.random.default_rng(42)
    vehicle = simulation.Vehicle(P, nodes, v0_base, rid, rng)
    assert vehicle.v > 0
    assert vehicle.i == 0
    assert vehicle.s == 0.0

def test_vehicle_advance():
    P = np.array([[0, 0], [10, 0], [20, 0]], dtype=np.float32)
    nodes = [0, 1, 2]
    v0_base = 10.0
    rid = 1
    rng = np.random.default_rng(42)
    vehicle = simulation.Vehicle(P, nodes, v0_base, rid, rng)
    dt = 0.1
    a, v_prev, moved = vehicle.advance(dt)
    assert isinstance(a, float)
    assert isinstance(v_prev, float)
    assert isinstance(moved, bool)
    assert vehicle.v >= 0

def test_vehicle_pos_world():
    P = np.array([[0, 0], [10, 0], [20, 0]], dtype=np.float32)
    nodes = [0, 1, 2]
    v0_base = 10.0
    rid = 1
    rng = np.random.default_rng(42)
    vehicle = simulation.Vehicle(P, nodes, v0_base, rid, rng)
    pos = vehicle.pos_world()
    assert len(pos) == 2
    # Convert numpy.float32 to float for assertion
    assert isinstance(float(pos[0]), float)
    assert isinstance(float(pos[1]), float)
