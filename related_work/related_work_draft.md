# 2. Related Work

*Draft, 2026-12-11. Every claim below was checked against the paper itself or the literature notes made from it
(`Things/gr-andy/wiki/`).*

## 2.1 Reinforcement learning for traffic signal control

Reinforcement learning (RL) has become the most studied approach to adaptive signal control, and most recent work
uses deep neural networks as the function approximator. Reviews of the field point out that this work rarely
leaves the simulator. Chen et al. (2022) found that 67 % of the papers they reviewed do not state where their
sensor data would come from. Han et al. (2023) note that only a few studies train and test in separate
environments, and that performance drops when they do. Benchmarks have also shown that published results are
fragile: in the RESCO benchmark, built on SUMO models of Cologne and Ingolstadt with calibrated demand, Ault and
Sharon (2021) found that earlier deep RL controllers were not robust to changes in sensing assumptions or to
non-stylized intersection layouts. In the same study, policy-gradient methods (IPPO, FMA2C) needed about 1,400
training episodes to converge, against about 100 for independent DQN.

## 2.2 Linear versus deep function approximation

A smaller line of work uses linear function approximation, which is cheaper to train and easier to inspect.
Alegre, Ziemke and Bazzan (2022) controlled 22 signals of a model of Cottbus, Germany, with true online SARSA(λ) and
a Fourier basis. Their method was clearly better than fixed-time control and at least as good as a rule-based
adaptive method. Sahachaiseree and Oguchi (2025), the base method of this thesis, trained a linear Q-function with
LSTDQ at one isolated synthetic intersection. It converged in 10–50 episodes, against 2,000–4,000 for
gradient-trained models, and its 160 weights can be read directly. Its test demand stayed well below capacity
(critical flow ratio 0.42 at most), and against gap-out actuated control the average learned agent was worse at
the highest demand. Ault, Hanna and Sharon (2020) trained an interpretable polynomial control function with
variants of DQN. It was as effective as a deep network and reduced delay by up to 19.4 % compared with actuated
control.

Direct comparisons of linear and deep RL are rare. The closest is Schreiber et al. (2022), who compared Q-learning
with a neural network (DQN), with XGBoost, and with a linear Fourier basis on two CityFlow scenarios built from
recorded flows (one intersection in Hangzhou, a 3 × 4 grid in Jinan). The linear agent trained fastest and came
close to the neural one in the grid (average travel time 308 s against 301 s); both beat MaxPressure (316 s). That
comparison used synthetic intersection layouts and fixed-time, SOTL and MaxPressure baselines. It did not include
the controller actually deployed at the intersection.

## 2.3 Evaluation against deployed controllers and real demand

Most studies compare learned controllers with fixed-time plans, MaxPressure or other RL methods. A few use the
controller that is actually deployed. Meess et al. (2024) set the timing parameters of a German traffic-actuated
controller with soft actor-critic in a SUMO model of Ingolstadt, and improved a performance index by 23.1 % over
the production control. Kwesiga, Guin and Hunter (2025) loaded GDOT's field timing for seven signals on North
Avenue in Atlanta into a controller emulator connected to a calibrated Vissim model. Multi-agent PPO tied the field
plan on mainline travel time in the coordinated direction (about 2 %) and reduced it by about 24 % in the other
direction, so the gain
came from serving the directions differently rather than from a uniform improvement. Their demand was one
afternoon peak hour of a single day, and the authors note it may not be the typical day the plan was designed for.

## 2.4 Gap

Among the studies reviewed for this thesis, none trains and tests on separate real days: demand is usually one
file, or two or three made-up levels. Linear and deep RL are rarely compared directly. When they are (Schreiber et
al., 2022), the comparison is on synthetic layouts without the deployed controller. When the deployed controller is
used (Kwesiga et al., 2025; Meess et al., 2024), only one deep method is tested and linear methods are absent. No
study, to our knowledge, compares linear and deep RL at the same field-calibrated intersection, against the
controller running there, on held-out days. That is the comparison this thesis makes, at a simple and a busier
signal in Atlanta, with the simulation built and checked from GDOT's ATSPM data.

## References

- Alegre, L. N., Ziemke, T., & Bazzan, A. L. C. (2022). Using reinforcement learning to control traffic signals in
  a real-world scenario: An approach based on linear function approximation. *IEEE Transactions on Intelligent
  Transportation Systems*, 23(7).
- Ault, J., Hanna, J. P., & Sharon, G. (2020). Learning an interpretable traffic signal control policy. In *Proc.
  AAMAS 2020*.
- Ault, J., & Sharon, G. (2021). Reinforcement learning benchmarks for traffic signal control. In *NeurIPS 2021
  Track on Datasets and Benchmarks*.
- Chen, R., Fang, F., & Sadeh, N. (2022). The real deal: A review of challenges and opportunities in moving
  reinforcement learning-based traffic signal control systems towards reality. *ATT Workshop at IJCAI 2022*
  (arXiv:2206.11996).
- Han, Y., Wang, M., & Leclercq, L. (2023). Leveraging reinforcement learning for dynamic traffic control: A survey
  and challenges for field implementation. *Communications in Transportation Research*.
- Kwesiga, D. K., Guin, A., & Hunter, M. (2025). Adaptive traffic signal control based on multi-agent reinforcement
  learning: Case study on a simulated real-world corridor. arXiv preprint (March 2025).
- Meess, H., Gerner, J., Hein, D., Schmidtner, S., Elger, G., & Bogenberger, K. (2024). First steps towards
  real-world traffic signal control optimisation by reinforcement learning. *Journal of Simulation*, 18(6),
  957–972.
- Sahachaiseree, S., & Oguchi, T. (2025). Interpretable intersection control by reinforcement learning agent with
  linear function approximator. *IET Intelligent Transport Systems*, 19, e70034.
- Schreiber, L. V., Alegre, L. N., Bazzan, A. L. C., & de O. Ramos, G. (2022). On the explainability and
  expressiveness of function approximation methods in RL-based traffic signal control. In *Proc. IJCNN 2022*.
  doi:10.1109/IJCNN55064.2022.9892422.
