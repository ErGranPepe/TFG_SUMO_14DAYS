import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import simulation

def test_parse_args():
    # Test argument parsing with minimal args
    try:
        # Mock sys.argv
        original_argv = sys.argv
        sys.argv = ['simulation.py', '--center-lat', '40.3316', '--center-lon', '-3.8752', '--dist', '100', '--res', '2', '--steps', '1']
        args = simulation.parse_args()
        assert args.center_lat == 40.3316
        assert args.center_lon == -3.8752
        assert args.dist == 100.0
        assert args.res == 2.0
        assert args.steps == 1
        sys.argv = original_argv
    except Exception as e:
        pytest.fail(f"Argument parsing test failed: {e}")

def test_parse_args_defaults():
    # Test default values
    try:
        original_argv = sys.argv
        sys.argv = ['simulation.py', '--center-lat', '40.0', '--center-lon', '-3.0', '--dist', '100', '--res', '2', '--steps', '1']
        args = simulation.parse_args()
        assert args.wind == 2.3  # default updated to match simulation.py
        assert args.dir == 225.0  # default updated to match simulation.py
        assert args.nu == 0.35  # default
        sys.argv = original_argv
    except Exception as e:
        pytest.fail(f"Default argument parsing test failed: {e}")
