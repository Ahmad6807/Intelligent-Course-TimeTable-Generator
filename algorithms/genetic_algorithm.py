import random
from typing import Dict, List, Optional, Tuple
from models.course import Course
from models.time_slot import TimeSlot
from algorithms.informed_search import heuristic

class GAOptimizer:
    def __init__(self, courses: List[Course], pop_size: int = 100, generations: int = 500,
                 crossover_rate: float = 0.8, mutation_rate: float = 0.1, elitism: int = 2,
                 tournament_size: int = 5):
        self.courses = courses
        self.pop_size = pop_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.elitism = elitism
        self.tournament_size = tournament_size

    def _create_individual(self) -> Dict[str, TimeSlot]:
        ind = {}
        for c in self.courses:
            if c.possible_slots:
                ind[c.name] = random.choice(c.possible_slots)
        return ind

    def _fitness(self, individual: Dict[str, TimeSlot]) -> int:
        return -heuristic(individual, self.courses)

    def _tournament_selection(self, population: List[Dict[str, TimeSlot]]) -> Dict[str, TimeSlot]:
        tournament = random.sample(population, min(len(population), self.tournament_size))
        return max(tournament, key=self._fitness)

    def _slot_from_parents(self, course: Course, *parents: Dict[str, TimeSlot]) -> Optional[TimeSlot]:
        """Return a real TimeSlot for the course, never None.

        A course without possible slots has no valid value, so it is left out of
        the individual instead of being stored as None.
        """
        for parent in parents:
            slot = parent.get(course.name)
            if isinstance(slot, TimeSlot):
                return slot
        if course.possible_slots:
            return random.choice(course.possible_slots)
        return None

    def _crossover(self, parent1: Dict[str, TimeSlot], parent2: Dict[str, TimeSlot]) -> Tuple[Dict[str, TimeSlot], Dict[str, TimeSlot]]:
        if random.random() > self.crossover_rate or not self.courses:
            return parent1.copy(), parent2.copy()

        crossover_point = random.randint(1, len(self.courses) - 1) if len(self.courses) > 1 else 1
        child1, child2 = {}, {}

        for idx, course in enumerate(self.courses):
            if idx < crossover_point:
                primary1, primary2 = parent1, parent2
            else:
                primary1, primary2 = parent2, parent1

            slot1 = self._slot_from_parents(course, primary1, primary2)
            if slot1 is not None:
                child1[course.name] = slot1

            slot2 = self._slot_from_parents(course, primary2, primary1)
            if slot2 is not None:
                child2[course.name] = slot2

        return child1, child2

    def _mutate(self, individual: Dict[str, TimeSlot]):
        if random.random() > self.mutation_rate or not self.courses:
            return

        course = random.choice(self.courses)
        if not course.possible_slots:
            return

        current = individual.get(course.name)
        if current is None:
            individual[course.name] = random.choice(course.possible_slots)
            return

        opts = [s for s in course.possible_slots if s != current]
        if opts:
            individual[course.name] = random.choice(opts)

    def solve(self) -> Optional[Dict[str, TimeSlot]]:
        if not self.courses:
            return {}

        population = [self._create_individual() for _ in range(self.pop_size)]

        for _ in range(self.generations):
            population.sort(key=self._fitness, reverse=True)

            if heuristic(population[0], self.courses) == 0:
                return population[0]

            new_population = population[:self.elitism]

            while len(new_population) < self.pop_size:
                p1 = self._tournament_selection(population)
                p2 = self._tournament_selection(population)
                c1, c2 = self._crossover(p1, p2)
                self._mutate(c1)
                self._mutate(c2)
                new_population.extend([c1, c2])

            population = new_population[:self.pop_size]

        population.sort(key=self._fitness, reverse=True)
        return population[0]

def run_ga(courses: List[Course], **kwargs) -> Optional[Dict[str, TimeSlot]]:
    """
    Main entry point for running the Genetic Algorithm.
    """
    optimizer = GAOptimizer(courses, **kwargs)
    return optimizer.solve()
