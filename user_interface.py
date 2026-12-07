"""Consistent input helpers for the EcoSphere simulator."""


def get_population(prompt):
    """Prompt until the user enters a non-negative whole number.

    A leading plus sign is accepted consistently (for example, +4). Decimal
    values, negative values, blank input, and ordinary text are rejected.
    """
    while True:
        response = input(prompt).strip()
        digits = response[1:] if response.startswith("+") else response
        if not digits or not digits.isdecimal():
            print("Invalid input. Enter a non-negative whole number, such as 20.")
            continue
        population = int(response)

        if population < 0:
            print("Population cannot be negative. Enter zero or a positive number.")
            continue
        return population


def begPreyPop():
    """Collect the initial prey population."""
    return get_population("Enter the starting prey population: ")


def begPredatorPop():
    """Collect the initial predator population."""
    return get_population("Enter the starting predator population: ")


if __name__ == "__main__":
    print(begPredatorPop())
