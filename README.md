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
- a Python API (`step(obs) -> cmd`) and the same ROS 2 topics as the car and sim-isaac.

## License

MIT (`LICENSE`), Copyright (c) 2026 UNICORN Racing (HMCLab, UNIST).
