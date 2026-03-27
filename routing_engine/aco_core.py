"""
GreenFleetSim – Improved Ant Colony Optimization
=================================================
Hybrid ACO with:
  - Dynamic pheromone update with adaptive evaporation decay
  - Elitist ant reinforcement
  - Traffic-aware edge costs
  - Convergence-based early stopping
  - Parallel ant simulation via concurrent.futures
"""

import logging
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import ACO_PARAMS, ENABLE_PARALLEL_ANTS, MAX_WORKERS

logger = logging.getLogger(__name__)


class ImprovedACO:
    """
    Improved Ant Colony Optimization for Vehicle Routing Problem.

    Features:
        - Nearest-neighbor heuristic for initial solution
        - Dynamic pheromone with adaptive evaporation
        - Elitist ant: best-so-far deposits extra pheromone
        - Early stopping on stagnation
        - Optional parallel ant simulation
    """

    def __init__(
        self,
        distance_matrix: np.ndarray,
        traffic_matrix: np.ndarray = None,
        params: dict = None,
    ):
        """
        Initialize ACO solver.

        Args:
            distance_matrix: NxN matrix of distances between cities
            traffic_matrix: NxN traffic-adjusted distance matrix (optional)
            params: ACO parameters dict (uses config defaults if None)
        """
        self.config = params or ACO_PARAMS
        self.n_cities = distance_matrix.shape[0]
        self.distance_matrix = distance_matrix
        self.traffic_matrix = (
            traffic_matrix if traffic_matrix is not None else distance_matrix
        )

        # ACO parameters
        self.n_ants = self.config["num_ants"]
        self.max_iterations = self.config["max_iterations"]
        self.alpha = self.config["alpha"]       # pheromone influence
        self.beta = self.config["beta"]         # heuristic influence
        self.evaporation_rate = self.config["evaporation_rate"]
        self.evaporation_decay = self.config["evaporation_decay"]
        self.min_evaporation = self.config["min_evaporation"]
        self.Q = self.config["Q"]
        self.elitist_weight = self.config["elitist_weight"]
        self.stagnation_limit = self.config["stagnation_limit"]

        # Initialize pheromone matrix with small uniform values
        initial_pheromone = 1.0 / self.n_cities
        self.pheromone = np.full(
            (self.n_cities, self.n_cities), initial_pheromone, dtype=np.float64
        )

        # Heuristic matrix (inverse of traffic-adjusted distance)
        with np.errstate(divide="ignore", invalid="ignore"):
            self.heuristic = np.where(
                self.traffic_matrix > 0,
                1.0 / self.traffic_matrix,
                0.0,
            )

        # Best solution tracking
        self.best_route = None
        self.best_cost = float("inf")
        self.convergence_history = []

        logger.info(
            f"ACO initialized: {self.n_cities} cities, "
            f"{self.n_ants} ants, {self.max_iterations} iterations"
        )

    def nearest_neighbor_solution(self, start: int = 0) -> list[int]:
        """
        Generate initial solution using nearest-neighbor heuristic.

        Args:
            start: Starting city index

        Returns:
            Route as list of city indices
        """
        visited = {start}
        route = [start]

        current = start
        for _ in range(self.n_cities - 1):
            # Find nearest unvisited city
            min_dist = float("inf")
            nearest = -1

            for j in range(self.n_cities):
                if j not in visited and self.traffic_matrix[current][j] < min_dist:
                    min_dist = self.traffic_matrix[current][j]
                    nearest = j

            if nearest == -1:
                break

            visited.add(nearest)
            route.append(nearest)
            current = nearest

        return route

    def _route_cost(self, route: list[int]) -> float:
        """Compute total cost of a route using traffic-adjusted distances."""
        total = 0.0
        for i in range(len(route) - 1):
            total += self.traffic_matrix[route[i]][route[i + 1]]
        # Return to depot
        total += self.traffic_matrix[route[-1]][route[0]]
        return total

    def _route_raw_distance(self, route: list[int]) -> float:
        """Compute raw distance of a route (no traffic adjustment)."""
        total = 0.0
        for i in range(len(route) - 1):
            total += self.distance_matrix[route[i]][route[i + 1]]
        total += self.distance_matrix[route[-1]][route[0]]
        return total

    def _select_next_city(
        self, current: int, visited: set, rng: np.random.Generator
    ) -> int:
        """
        Probabilistically select next city based on pheromone and heuristic.

        Args:
            current: Current city index
            visited: Set of already-visited city indices
            rng: NumPy random generator

        Returns:
            Selected city index
        """
        probabilities = np.zeros(self.n_cities)

        for j in range(self.n_cities):
            if j not in visited:
                tau = self.pheromone[current][j] ** self.alpha
                eta = self.heuristic[current][j] ** self.beta
                probabilities[j] = tau * eta

        total = probabilities.sum()
        if total == 0:
            # Fallback: uniform random among unvisited
            unvisited = [j for j in range(self.n_cities) if j not in visited]
            if not unvisited:
                return current
            return rng.choice(unvisited)

        probabilities /= total
        return rng.choice(self.n_cities, p=probabilities)

    def _construct_solution(self, rng: np.random.Generator) -> list[int]:
        """
        Single ant constructs a complete tour.

        Args:
            rng: NumPy random generator

        Returns:
            Route as list of city indices
        """
        start = rng.integers(0, self.n_cities)
        visited = {start}
        route = [start]

        for _ in range(self.n_cities - 1):
            next_city = self._select_next_city(route[-1], visited, rng)
            visited.add(next_city)
            route.append(next_city)

        return route

    def _update_pheromones(self, all_routes: list[tuple[list[int], float]]):
        """
        Update pheromone matrix with evaporation and ant deposits.

        Features:
        - Global evaporation
        - Proportional deposit by each ant
        - Elitist reinforcement for best-so-far ant
        """
        # Evaporation
        self.pheromone *= (1.0 - self.evaporation_rate)

        # Ensure minimum pheromone level
        min_pheromone = 1e-6
        self.pheromone = np.maximum(self.pheromone, min_pheromone)

        # Ant deposits
        for route, cost in all_routes:
            if cost > 0:
                deposit = self.Q / cost
                for i in range(len(route) - 1):
                    self.pheromone[route[i]][route[i + 1]] += deposit
                    self.pheromone[route[i + 1]][route[i]] += deposit
                # Closing edge (return to start)
                self.pheromone[route[-1]][route[0]] += deposit
                self.pheromone[route[0]][route[-1]] += deposit

        # Elitist ant reinforcement
        if self.best_route is not None and self.best_cost > 0:
            elite_deposit = (self.Q / self.best_cost) * self.elitist_weight
            for i in range(len(self.best_route) - 1):
                self.pheromone[self.best_route[i]][self.best_route[i + 1]] += elite_deposit
                self.pheromone[self.best_route[i + 1]][self.best_route[i]] += elite_deposit
            self.pheromone[self.best_route[-1]][self.best_route[0]] += elite_deposit
            self.pheromone[self.best_route[0]][self.best_route[-1]] += elite_deposit

        # Adaptive evaporation decay
        self.evaporation_rate = max(
            self.min_evaporation,
            self.evaporation_rate * self.evaporation_decay,
        )

    def optimize(self) -> tuple[list[int], float]:
        """
        Run the full ACO optimization loop.

        Returns:
            Tuple of (best_route, best_cost)
        """
        logger.info("Starting ACO optimization...")

        # Initialize with nearest-neighbor solution
        nn_route = self.nearest_neighbor_solution(0)
        nn_cost = self._route_cost(nn_route)
        self.best_route = nn_route
        self.best_cost = nn_cost
        self.convergence_history.append(nn_cost)
        logger.info(f"Initial NN solution cost: {nn_cost:.2f}")

        stagnation_counter = 0

        for iteration in range(self.max_iterations):
            all_routes = []

            if ENABLE_PARALLEL_ANTS and self.n_cities > 10:
                # Parallel ant simulation
                with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                    futures = []
                    for ant_id in range(self.n_ants):
                        rng = np.random.default_rng(
                            seed=iteration * self.n_ants + ant_id
                        )
                        futures.append(
                            executor.submit(self._construct_solution, rng)
                        )

                    for future in as_completed(futures):
                        route = future.result()
                        cost = self._route_cost(route)
                        all_routes.append((route, cost))
            else:
                # Sequential ant simulation
                for ant_id in range(self.n_ants):
                    rng = np.random.default_rng(
                        seed=iteration * self.n_ants + ant_id
                    )
                    route = self._construct_solution(rng)
                    cost = self._route_cost(route)
                    all_routes.append((route, cost))

            # Find iteration best
            iter_best_route, iter_best_cost = min(all_routes, key=lambda x: x[1])

            # Update global best
            if iter_best_cost < self.best_cost:
                improvement = (
                    (self.best_cost - iter_best_cost) / self.best_cost * 100
                )
                self.best_route = iter_best_route
                self.best_cost = iter_best_cost
                stagnation_counter = 0
                if iteration % 10 == 0:
                    logger.debug(
                        f"Iteration {iteration}: New best = {self.best_cost:.2f} "
                        f"(improved {improvement:.2f}%)"
                    )
            else:
                stagnation_counter += 1

            self.convergence_history.append(self.best_cost)

            # Update pheromones
            self._update_pheromones(all_routes)

            # Early stopping on stagnation
            if stagnation_counter >= self.stagnation_limit:
                logger.info(
                    f"Early stopping at iteration {iteration} "
                    f"(no improvement for {self.stagnation_limit} iterations)"
                )
                break

        raw_distance = self._route_raw_distance(self.best_route)
        logger.info(
            f"ACO complete. Best cost: {self.best_cost:.2f}, "
            f"Raw distance: {raw_distance:.2f} km, "
            f"Iterations: {len(self.convergence_history)}"
        )

        return self.best_route, self.best_cost

    def get_stats(self) -> dict:
        """Return optimization statistics."""
        return {
            "best_cost": self.best_cost,
            "raw_distance": self._route_raw_distance(self.best_route)
            if self.best_route
            else 0,
            "iterations_run": len(self.convergence_history),
            "final_evaporation_rate": round(self.evaporation_rate, 4),
            "convergence_history": self.convergence_history,
        }
