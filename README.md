<!-- ur-header:start -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/unicorn-racing/.github/main/profile/assets/logo-dark.png">
    <img src="https://raw.githubusercontent.com/unicorn-racing/.github/main/profile/assets/logo-light.png" alt="UNICORN Racing" width="150">
  </picture>
</p>

<h1 align="center">sim-lite</h1>

<p align="center"><b>The UNICORN race car on any computer: CPU, no NVIDIA, the same car model and sensors as <a href="https://github.com/unicorn-racing/sim-isaac">sim-isaac</a></b></p>

<p align="center">
  <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-2ED47A?style=flat-square">
  <img alt="MuJoCo" src="https://img.shields.io/badge/MuJoCo-CPU-6E8BFF?style=flat-square">
  <img alt="status: in development" src="https://img.shields.io/badge/status-in%20development-F2A93B?style=flat-square">
</p>
<!-- ur-header:end -->

**In development.** A light version of [sim-isaac](https://github.com/unicorn-racing/sim-isaac):

- the car: the single-track model fitted to the real car (tires, steering servo and drive delays), pure numpy;
- the world: the track and the lab hall in MuJoCo;
- sensors: 2D lidar (Hokuyo, GL-5), IMU, wheel speed, camera;
- a Python API (`reset` / `step`) and, later, the same ROS 2 topics as the car and sim-isaac.

| Part | Status |
|---|---|
| Car model (`sim_lite.vehicle`) | done: same trajectories as sim-isaac to 1e-9 (`tests/test_equivalence.py`) |
| World (track walls in MuJoCo) | next |
| Sensors (2D lidar, IMU, wheel speed, camera) | next |
| Python API (`reset` / `step`) | next |
| ROS 2 bridge (optional) | later |

## Install

```bash
git clone https://github.com/unicorn-racing/sim-lite.git && cd sim-lite
pip install -e ".[test]"      # numpy and pyyaml only; Linux and macOS
pytest                        # about 2 s
```

## The car

```python
from sim_lite.vehicle import SingleTrackModel

car = SingleTrackModel(condition="normal")      # tire set: "normal" (grip), "slick", "taped" (most slippery)
s = car.init_state()                            # at rest; init_state(n=64) for 64 cars in parallel
for k in range(400):
    s = car.step(s, car.from_ackermann(speed=4.0, steering_angle=0.1), dt=0.01)
print(s["x"], s["y"], s["yaw"], s["vx"], s["vy"], s["r"])
```

- Inputs are the two commands the real car's VESC gets (motor ERPM, servo position); `from_ackermann` converts an
  Ackermann command with the car's `vesc.yaml` gains.
- Inside: single-track body with Pacejka tires per axle (combined slip, load transfer), the steering servo
  (about 55 ms delay and 10 ms lag) and the VESC speed controller and drivetrain.
- Parameters: `sim_lite/vehicle/params/vehicle_params_v2.yaml`, identified on the real car (SRX_R_1) from 40 runs on
  three tire sets (peak friction about 1.3, 0.6 and 0.4). Use `dt` = 10 ms or a multiple; that is the step it was fitted with.

## Where it comes from

The car model and its parameter file are copied unchanged from sim-isaac (`unicorn_sim/sim/single_track_model.py`,
`unicorn_sim/params/vehicle_params_v2.yaml`, commit `c2caa53`). `tools/make_reference.py` runs the sim-isaac model on the
command sequences of `tests/reference_cases.py` and stores the result in `tests/data/reference_sim_isaac.npz`;
`tests/test_equivalence.py` checks sim-lite against it (today the difference is exactly 0; a 1e-9 relative change in
one tire coefficient already fails the test). Sources and commits are listed in `NOTICE`.

## License

MIT (`LICENSE`), Copyright (c) 2026 UNICORN Racing (HMCLab, UNIST).
