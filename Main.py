# Imports
import pygame
import random
import sys
import threading
import time
from collections import deque

from population_ai import analyze_city

pygame.init()

# City Problem Heatmap
heatmap_enabled = False
heatmap_mode = "Pollution"
HEATMAP_MODES = ["Pollution", "Water", "Energy", "Transit"]

# Window Configuration
WIDTH = 1000
HEIGHT = 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SUPERCITY")
clock = pygame.time.Clock()
FPS = 60

# Colors
BACKGROUND = (22, 30, 42)
PANEL = (32, 45, 60)
WHITE = (245, 248, 250)
GREEN = (70, 200, 125)
MUTED = (155, 170, 185)
RED = (230, 80, 80)
YELLOW = (230, 190, 70)
BLUE = (45, 130, 220)
DARK_BLUE = (25, 85, 155)
DAM_COLOR = (120, 125, 135)

# Fonts
title_font = pygame.font.Font(None, 58)
subtitle_font = pygame.font.Font(None, 28)
small_font = pygame.font.Font(None, 20)
building_font = pygame.font.Font(None, 18)

# Game State
game_state = "menu"
game_mode = None
difficulty = "Medium"
map_size = "Medium"

# Difficulty Settings
DIFFICULTY_SETTINGS = {"Easy": 0.75, "Medium": 0.50, "Hard": 0.00}

# Map Settings
MAP_SIZES = {
    "Small": (6, 5, 75),
    "Medium": (10, 7, 58),
    "Big": (16, 11, 35)
}
GRID_COLS, GRID_ROWS, TILE_SIZE = MAP_SIZES[map_size]

# Building Data
buildings = {
    "House": {"cost": 150, "population": 20, "pollution": 0, "jobs": 0, "energy": -5, "water": 5, "color": (210, 180, 140)},
    "Park": {"cost": 100, "population": 0, "pollution": -5, "jobs": 0, "energy": 0, "water": 3, "color": (50, 190, 90)},
    "Factory": {"cost": 300, "population": 0, "pollution": 25, "jobs": 30, "energy": -20, "water": 15, "color": (120, 125, 135)},
    "Solar Farm": {"cost": 250, "population": 0, "pollution": -10, "jobs": 8, "energy": 40, "water": 0, "color": (70, 160, 220)},
    "Road": {"cost": 25, "population": 0, "pollution": 0, "jobs": 0, "energy": 0, "water": 0, "color": (65, 70, 80)},
    "Supermarket": {"cost": 250, "population": 0, "pollution": 3, "jobs": 10, "energy": -10, "water": 5, "color": (230, 190, 70)},
    "Water Treatment Plant": {"cost": 250, "population": 0, "pollution": 2, "jobs": 5, "energy": -10, "water": 2, "color": (80, 190, 210)},
    "Hydroelectric Plant": {"cost": 300, "population": 0, "pollution": 0, "jobs": 8, "energy": 0, "water": 0, "color": (100, 150, 220)},
    "Recycling Centre": {"cost": 350, "population": 0, "pollution": 0, "jobs": 12, "energy": -8, "water": 3, "waste_capacity": 30, "color": (70, 190, 130)},
    "Bus Stop": {"cost": 100, "population": 0, "pollution": 0, "jobs": 0, "energy": 0, "water": 0, "color": (245, 175, 40)}

}

# Keyboard Mapping
KEY_TO_TOOL = {
    pygame.K_1: "House", pygame.K_2: "Park", pygame.K_3: "Factory",
    pygame.K_4: "Solar Farm", pygame.K_5: "Road", pygame.K_6: "Supermarket",
    pygame.K_7: "Water Block", pygame.K_8: "Dam Wall",
    pygame.K_9: "Hydroelectric Plant", pygame.K_0: "Delete",
    pygame.K_b: "Bus Stop", pygame.K_t: "Water Treatment Plant",
    pygame.K_KP1: "House", pygame.K_KP2: "Park", pygame.K_KP3: "Factory",
    pygame.K_KP4: "Solar Farm", pygame.K_KP5: "Road",
    pygame.K_KP6: "Supermarket", pygame.K_KP7: "Water Block",
    pygame.K_KP8: "Dam Wall", pygame.K_KP9: "Hydroelectric Plant",
    pygame.K_KP0: "Delete",
    pygame.K_c: "Recycling Centre",
}
selected_building = "House"
tool_message = "Selected tool: House"
tool_message_time = 0

# Bus and Passenger Settings
BUS_COST = 200
BUS_SPEED = 2.0
BUS_REVENUE = 5
BUS_CAPACITY = 10
STOP_CAPACITY = 20
PASSENGER_INTERVAL = 3.0
buses = []
bus_trips = 0
bus_stop_passengers = {}
passengers_transported = 0
passenger_timer = 0.0
bus_deployment_index = 0

# City Data
money = 1200
population = 0
pollution = 0
city_grid = []
water_grid = []
dam_grid = []

# Waste Management System
waste_accumulated = 0.0
total_waste_generated = 0.0
total_waste_processed = 0.0
waste_timer = 0.0
WASTE_UPDATE_INTERVAL = 10.0
WASTE_PER_CITIZEN = 0.01
FACTORY_WASTE = 5.0
SUPERMARKET_WASTE = 3.0


# Water Costs
WATER_BLOCK_COST = 20
DAM_WALL_COST = 100

# Economy
# Weather Settings
WEATHER_DURATION = 45.0
WEATHER_TYPES = ["Sunny", "Rain", "Drought", "Heatwave", "Storm"]
current_weather = "Sunny"
weather_timer = WEATHER_DURATION

WEATHER_BUS_SPEED = {
    "Sunny": 1.0,
    "Rain": 1.0,
    "Drought": 1.0,
    "Heatwave": 1.0,
    "Storm": 0.75
}

TAX_INTERVAL = 10000
TAX_PER_CUSTOMER = 1
CUSTOMERS_PER_SUPERMARKET = 50
last_tax_time = pygame.time.get_ticks()
tax_collected = 0

# Population AI
AI_UPDATE_INTERVAL = 60
ai_result = None
ai_error = None
ai_busy = False
ai_last_request = 0
ai_lock = threading.Lock()
ai_scroll = 0
AI_SCROLL_SPEED = 40

# AI Urban Planner
planner_mode = False
planner_busy = False
planner_result = None
planner_error = None
planner_scenario = None
planner_generation = 0

print("Welcome to SUPERCITY!")
print("Enjoy!")


# Layout
def get_game_layout():
    width, height = screen.get_size()
    panel_width = min(250, max(210, width // 4))
    left_width = width - panel_width - 60

    # Keep the grid below the dashboards and above the controls.
    grid_y = 285
    controls_top = height - 105
    available_height = max(20, controls_top - grid_y - 10)
    available_width = max(20, left_width - 40)

    base_tile = MAP_SIZES[map_size][2]
    tile_size = min(
        base_tile,
        available_height // GRID_ROWS,
        available_width // GRID_COLS
    )
    tile_size = max(12, tile_size)

    grid_width = GRID_COLS * tile_size
    grid_x = 30 + (left_width - grid_width) // 2
    panel_x = width - panel_width - 25
    panel_height = max(180, height - 310)
    ai_panel = pygame.Rect(panel_x, 285, panel_width, panel_height)

    return grid_x, grid_y, tile_size, ai_panel


# Grid Adjacency
def adjacent_cells(row, col):
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nr, nc = row + dr, col + dc
        if 0 <= nr < GRID_ROWS and 0 <= nc < GRID_COLS:
            yield nr, nc


def has_adjacent_road(row, col):
    return any(city_grid[r][c] == "Road" for r, c in adjacent_cells(row, col))


def has_adjacent_water(row, col):
    return any(water_grid[r][c] for r, c in adjacent_cells(row, col))


def has_adjacent_dam(row, col):
    return any(dam_grid[r][c] for r, c in adjacent_cells(row, col))


# Passenger System
def sync_bus_stops():
    global bus_stop_passengers
    updated = {}
    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            if city_grid[row][col] == "Bus Stop":
                updated[(row, col)] = bus_stop_passengers.get((row, col), 0)
    bus_stop_passengers = updated


def reset_passengers():
    global bus_stop_passengers, passengers_transported, passenger_timer
    bus_stop_passengers = {}
    passengers_transported = 0
    passenger_timer = 0.0
    sync_bus_stops()


def update_passenger_generation(delta_time):
    global passenger_timer
    sync_bus_stops()
    passenger_timer += delta_time

    while passenger_timer >= PASSENGER_INTERVAL:
        passenger_timer -= PASSENGER_INTERVAL

        # Each house generates one passenger per interval if beside a stop.
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                if city_grid[row][col] != "House":
                    continue

                for nr, nc in adjacent_cells(row, col):
                    stop = (nr, nc)
                    if stop in bus_stop_passengers:
                        if bus_stop_passengers[stop] < STOP_CAPACITY:
                            bus_stop_passengers[stop] += 1
                        break


def get_bus_stops():
    """Return every bus stop currently built in the city."""
    return [
        (row, col)
        for row in range(GRID_ROWS)
        for col in range(GRID_COLS)
        if city_grid[row][col] == "Bus Stop"
    ]


def find_bus_route(start_stop, end_stop):
    """Find a road-only route between two bus stops using BFS."""
    if start_stop == end_stop:
        return None

    start_roads = [
        cell for cell in adjacent_cells(*start_stop)
        if city_grid[cell[0]][cell[1]] == "Road"
    ]
    end_roads = {
        cell for cell in adjacent_cells(*end_stop)
        if city_grid[cell[0]][cell[1]] == "Road"
    }

    if not start_roads or not end_roads:
        return None

    queue = deque([[road] for road in start_roads])
    visited = set(start_roads)

    while queue:
        road_path = queue.popleft()
        current = road_path[-1]

        if current in end_roads:
            return [start_stop] + road_path + [end_stop]

        for neighbour in adjacent_cells(*current):
            if (
                city_grid[neighbour[0]][neighbour[1]] == "Road"
                and neighbour not in visited
            ):
                visited.add(neighbour)
                queue.append(road_path + [neighbour])

    return None


def handle_bus_stop(bus):
    """Unload passengers and board waiting passengers once per arrival."""
    global passengers_transported

    stop = bus.get("current_stop")
    if stop not in bus_stop_passengers:
        return

    if bus.get("last_processed_stop") == stop:
        return

    bus["last_processed_stop"] = stop

    # Passengers get off when the bus reaches its next stop.
    if bus["passengers"] > 0:
        delivered = bus["passengers"]
        passengers_transported += delivered
        bus["passengers"] = 0
        print(
            f"Bus {bus['id']} delivered {delivered} passengers. "
            f"Total: {passengers_transported}",
            flush=True
        )

    # Board only the people waiting at this particular stop.
    waiting = bus_stop_passengers[stop]
    picked_up = min(waiting, BUS_CAPACITY)
    bus["passengers"] = picked_up
    bus_stop_passengers[stop] -= picked_up

    if picked_up:
        print(
            f"Bus {bus['id']} picked up {picked_up} passengers at {stop}.",
            flush=True
        )


def choose_next_bus_stop(bus):
    """Choose this bus's own best destination without copying another bus."""
    current_stop = bus.get("current_stop")
    stops = get_bus_stops()

    if current_stop not in stops or len(stops) < 2:
        bus["target_stop"] = None
        bus["path"] = []
        return False

    # Do not send two buses to the same destination when another destination
    # is available. Each bus keeps its own target until it reaches that stop.
    reserved_stops = {
        other.get("target_stop")
        for other in buses
        if other is not bus and other.get("target_stop") is not None
    }

    candidates = []
    for stop in stops:
        if stop == current_stop:
            continue

        path = find_bus_route(current_stop, stop)
        if path is None:
            continue

        candidates.append({
            "stop": stop,
            "path": path,
            "waiting": bus_stop_passengers.get(stop, 0),
            "distance": len(path)
        })

    if not candidates:
        bus["target_stop"] = None
        bus["path"] = []
        return False

    # Avoid immediately reversing to the stop this bus just left, unless
    # that is the only reachable destination.
    previous_stop = bus.get("previous_stop")
    forward_candidates = [
        item for item in candidates
        if item["stop"] != previous_stop
    ]
    if forward_candidates:
        candidates = forward_candidates

    # Prefer stops not already assigned to another bus.
    unreserved = [
        item for item in candidates
        if item["stop"] not in reserved_stops
    ]
    if unreserved:
        candidates = unreserved

    # Highest passenger queue wins; ties go to the closest reachable stop.
    # A small per-bus rotation breaks remaining ties so buses spread out.
    candidates.sort(
        key=lambda item: (
            -item["waiting"],
            item["distance"],
            (item["stop"][0] * 31 + item["stop"][1] * 17 + bus["id"]) % 97
        )
    )

    chosen = candidates[0]
    bus["target_stop"] = chosen["stop"]
    bus["path"] = chosen["path"]
    bus["segment"] = 0
    bus["progress"] = 0.0
    bus["position"] = (
        float(current_stop[0]),
        float(current_stop[1])
    )

    print(
        f"Bus {bus['id']} heading from {current_stop} to "
        f"{bus['target_stop']} (queue: {chosen['waiting']}).",
        flush=True
    )
    return True


def deploy_bus():
    global money, bus_deployment_index

    stops = get_bus_stops()
    if len(stops) < 2:
        print("Build at least two Bus Stops connected by roads first.", flush=True)
        return False

    if game_mode == "normal" and money < BUS_COST:
        print("Not enough money to deploy a bus!", flush=True)
        return False

    # Start buses at different stops in rotation. This prevents every new
    # bus from spawning on top of the first bus and following it in a line.
    start_stop = stops[bus_deployment_index % len(stops)]
    bus_deployment_index += 1

    # If the selected stop is already occupied by a bus, use the least
    # occupied stop instead.
    occupied_counts = {
        stop: sum(1 for other in buses if other.get("current_stop") == stop)
        for stop in stops
    }
    start_stop = min(
        stops,
        key=lambda stop: (
            occupied_counts[stop],
            (stops.index(stop) - bus_deployment_index) % len(stops)
        )
    )

    if game_mode == "normal":
        money -= BUS_COST

    bus = {
        "id": len(buses) + 1,
        "current_stop": start_stop,
        "previous_stop": None,
        "target_stop": None,
        "path": [],
        "segment": 0,
        "progress": 0.0,
        "position": (float(start_stop[0]), float(start_stop[1])),
        "passengers": 0,
        "last_processed_stop": None
    }

    buses.append(bus)
    handle_bus_stop(bus)

    if not choose_next_bus_stop(bus):
        buses.remove(bus)
        if game_mode == "normal":
            money += BUS_COST
        print("No connected route could be found for this bus.", flush=True)
        return False

    print(f"Bus {bus['id']} deployed independently!", flush=True)
    return True

def update_buses(delta_time):
    global money, bus_trips

    def get_traffic_factor(row, col, active_bus):
        traffic_pressure = 0
        nearby_roads = 0

        # Examine the surrounding 3x3 area.
        for r in range(max(0, int(row) - 1), min(GRID_ROWS, int(row) + 2)):
            for c in range(max(0, int(col) - 1), min(GRID_COLS, int(col) + 2)):
                building = city_grid[r][c]

                if building == "House":
                    traffic_pressure += 1

                elif building == "Factory":
                    traffic_pressure += 2.5

                elif building == "Supermarket":
                    traffic_pressure += 1.5

                elif building == "Road" and (r, c) != (int(row), int(col)):
                    nearby_roads += 1

        # Nearby buses contribute additional congestion.
        for other_bus in buses:
            if other_bus is active_bus:
                continue

            other_position = other_bus.get("position")

            if other_position is not None:
                distance = (
                    abs(other_position[0] - row)
                    + abs(other_position[1] - col)
                )

                if distance <= 1.0:
                    traffic_pressure += 1.5

        # More surrounding roads provide additional capacity.
        road_capacity = 1 + nearby_roads * 0.25
        congestion = traffic_pressure / road_capacity

        # Never allow traffic to completely stop a bus.
        return max(0.35, 1.0 / (1.0 + congestion * 0.12))

    # Update each bus independently.
    for bus in list(buses):
        path = bus.get("path", [])

        if len(path) < 2:
            choose_next_bus_stop(bus)
            path = bus.get("path", [])

            if len(path) < 2:
                continue

        movement_remaining = (
            BUS_SPEED * WEATHER_BUS_SPEED[current_weather] * delta_time
        )

        safety_counter = 0

        while movement_remaining > 0 and safety_counter < 100:
            safety_counter += 1
            path = bus["path"]

            if len(path) < 2:
                break

            next_segment = bus["segment"] + 1

            if next_segment >= len(path):
                break

            current_tile = path[bus["segment"]]
            next_tile = path[next_segment]

            # Calculate congestion on the current road segment.
            traffic_factor = get_traffic_factor(
                current_tile[0],
                current_tile[1],
                bus
            )

            # Congestion reduces the distance the bus can travel.
            distance_left = 1.0 - bus["progress"]
            available_distance = movement_remaining * traffic_factor

            movement = min(available_distance, distance_left)

            bus["progress"] += movement
            movement_remaining -= movement / traffic_factor

            progress = bus["progress"]

            row = current_tile[0] + (
                next_tile[0] - current_tile[0]
            ) * progress

            col = current_tile[1] + (
                next_tile[1] - current_tile[1]
            ) * progress

            bus["position"] = (row, col)

            if bus["progress"] >= 1.0 - 1e-9:
                bus["segment"] = next_segment
                bus["progress"] = 0.0

                bus["position"] = (
                    float(path[next_segment][0]),
                    float(path[next_segment][1])
                )

                # Only the destination bus stop completes a trip.
                if bus["segment"] == len(path) - 1:
                    arrived_stop = bus["target_stop"]
                    old_stop = bus["current_stop"]

                    bus["previous_stop"] = old_stop
                    bus["current_stop"] = arrived_stop

                    bus_trips += 1

                    if game_mode == "normal":
                        money += BUS_REVENUE

                    print(
                        f"Bus {bus['id']} arrived at {arrived_stop}. "
                        f"Completed journeys: {bus_trips}",
                        flush=True
                    )

                    handle_bus_stop(bus)
                    choose_next_bus_stop(bus)

                    # Continue the new route next frame.
                    break

# Water Statistics
def get_water_statistics():
    water_demand = 0
    water_supply = 0
    connected_plants = 0
    disconnected_plants = 0

    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            name = city_grid[row][col]
            if name is None:
                continue

            water_demand += buildings[name]["water"]

            if name == "Water Treatment Plant":
                if has_adjacent_water(row, col):
                    plant_supply = 40

                    if current_weather == "Rain":
                        plant_supply += 20
                    elif current_weather == "Drought":
                        plant_supply = 20

                    water_supply += plant_supply
                    connected_plants += 1
                else:
                    disconnected_plants += 1

    water_blocks = sum(sum(1 for value in row if value) for row in water_grid)
    dam_walls = sum(sum(1 for value in row if value) for row in dam_grid)

    return {
        "supply": water_supply,
        "demand": water_demand,
        "surplus": water_supply - water_demand,
        "shortage": max(0, water_demand - water_supply),
        "water_blocks": water_blocks,
        "dam_walls": dam_walls,
        "connected_treatment_plants": connected_plants,
        "disconnected_treatment_plants": disconnected_plants,
        "shortage_active": water_supply < water_demand
    }


# Energy Statistics
def get_energy_statistics():
    energy_generated = 0
    energy_consumed = 0
    hydro_generated = 0

    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            name = city_grid[row][col]
            if name is None:
                continue

            energy = buildings[name]["energy"]

            # Heatwaves increase energy demand.
            if current_weather == "Heatwave":
                if name == "House":
                    energy -= 2
                elif name == "Factory":
                    energy -= 5
                elif name == "Supermarket":
                    energy -= 3
                elif name == "Water Treatment Plant":
                    energy -= 2

            # Storms reduce solar generation.
            if current_weather == "Storm" and name == "Solar Farm":
                energy = energy // 2

            if energy > 0:
                energy_generated += energy
            elif energy < 0:
                energy_consumed += abs(energy)

            if name == "Hydroelectric Plant" and has_adjacent_dam(row, col):
                hydro_generated += 30

    energy_generated += hydro_generated
    surplus = energy_generated - energy_consumed

    renewable_percentage = (
        min(energy_generated, energy_consumed) / energy_consumed * 100
        if energy_consumed > 0 else 0
    )

    return {
        "generated": energy_generated,
        "consumed": energy_consumed,
        "surplus": surplus,
        "hydroelectric_generated": hydro_generated,
        "renewable_percentage": renewable_percentage
    }


# Power and Business Status
def is_power_blackout():
    return get_energy_statistics()["surplus"] < 0


def get_business_efficiency():
    efficiency = 1.0

    if is_power_blackout():
        efficiency *= DIFFICULTY_SETTINGS[difficulty]

    if get_water_statistics()["shortage_active"]:
        efficiency *= 0.5

    return efficiency


# Employment
def get_available_jobs():
    available_jobs = 0
    blackout = is_power_blackout()
    power_efficiency = DIFFICULTY_SETTINGS[difficulty]
    water_shortage = get_water_statistics()["shortage_active"]

    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            name = city_grid[row][col]
            if name is None:
                continue

            jobs = buildings[name]["jobs"]

            if blackout and name in ["Factory", "Supermarket"]:
                jobs = int(jobs * power_efficiency)

            if water_shortage and name in ["Factory", "Supermarket"]:
                jobs = int(jobs * 0.5)

            available_jobs += jobs

    available_jobs += len(buses) * 2
    return available_jobs


# City Statistics for AI
def get_city_statistics():
    building_counts = {name: 0 for name in buildings}

    for row in city_grid:
        for name in row:
            if name is not None:
                building_counts[name] += 1

    available_jobs = get_available_jobs()
    employed = min(population, available_jobs)
    unemployed = max(0, population - employed)
    employment_rate = employed / population * 100 if population > 0 else 0

    energy = get_energy_statistics()
    water = get_water_statistics()

    return {
        "map_size": map_size,
        "game_mode": game_mode,
        "difficulty": difficulty,
        "weather": {
            "current": current_weather,
            "time_remaining": round(weather_timer),
            "effects": {
                "rain": "Treatment plants produce 50% more water.",
                "drought": "Treatment plants produce 50% less water.",
                "heatwave": "Buildings consume additional energy.",
                "storm": "Solar generation is reduced and buses move slower.",
                "sunny": "Normal operating conditions."
            }[current_weather.lower()]
        },
        "budget": "Unlimited" if game_mode == "free" else money,
        "population": population,
        "pollution": pollution,
        "employment": {
            "available_jobs": available_jobs,
            "employed": employed,
            "unemployed": unemployed,
            "employment_rate": round(employment_rate, 1)
        },
        "energy": energy,
        "power_status": "Blackout" if energy["surplus"] < 0 else "Stable",
        "water": water,
        "water_status": "Shortage" if water["shortage_active"] else "Sufficient",
        "business_efficiency": round(get_business_efficiency() * 100, 1),
        "buildings": building_counts,
        "buses": {
            "active_buses": len(buses),
            "completed_journeys": bus_trips
        },
        "public_transport": {
            "active_buses": len(buses),
            "passengers_waiting": sum(bus_stop_passengers.values()),
            "passengers_on_buses": sum(bus["passengers"] for bus in buses),
            "passengers_transported": passengers_transported
        },
            "last_tax_collected": tax_collected,
        "waste": {
            "accumulated": round(waste_accumulated, 1),
            "generated_total": round(total_waste_generated, 1),
            "processed_total": round(total_waste_processed, 1),
            "recycling_centres": building_counts["Recycling Centre"],
            "capacity_per_interval": (
                building_counts["Recycling Centre"]
                * buildings["Recycling Centre"]["waste_capacity"]
            )
        }
    }


# Wrapped Text
def draw_wrapped_text(surface, message, font, color, x, y, max_width):
    words = str(message).split()
    lines = []
    current_line = ""

    for word in words:
        test_line = current_line + " " + word if current_line else word
        if font.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    for line in lines:
        surface.blit(font.render(line, True, color), (x, y))
        y += font.get_linesize() + 3

    return y


# Population AI
def run_population_ai(city_stats):
    global ai_result, ai_error, ai_busy

    try:
        result = analyze_city(city_stats)
        with ai_lock:
            ai_result = result
            ai_error = None

    except Exception as error:
        print("POPULATION AI ERROR:", repr(error), flush=True)
        with ai_lock:
            ai_error = str(error)

    finally:
        with ai_lock:
            ai_busy = False


def request_population_ai(city_stats):
    global ai_busy, ai_error

    with ai_lock:
        if ai_busy:
            return False
        ai_busy = True
        ai_error = None

    thread = threading.Thread(
        target=run_population_ai,
        args=(city_stats,),
        daemon=True
    )
    thread.start()
    return True


# AI Urban Planner

def build_planning_scenario(building_name, row, col):
    """Create a before/after scenario from the game's actual building rules."""
    if building_name not in buildings:
        return None
    if city_grid[row][col] is not None or water_grid[row][col]:
        return None

    building = buildings[building_name]
    energy_before = get_energy_statistics()
    water_before = get_water_statistics()
    jobs_before = get_available_jobs()

    projected_population = population + building["population"]
    projected_pollution = pollution + building["pollution"]
    projected_jobs = jobs_before + building["jobs"]
    added_energy_use = max(0, -building["energy"])
    added_energy_generation = max(0, building["energy"])
    if current_weather == "Heatwave":
        added_energy_use += {
            "House": 2, "Factory": 5, "Supermarket": 3,
            "Water Treatment Plant": 2
        }.get(building_name, 0)
    if current_weather == "Storm" and building_name == "Solar Farm":
        added_energy_generation = 20

    projected_energy_consumption = energy_before["consumed"] + added_energy_use
    projected_energy_generation = energy_before["generated"] + added_energy_generation
    projected_water_demand = water_before["demand"] + building["water"]
    projected_water_supply = water_before["supply"]

    # New infrastructure only produces resources when correctly connected.
    if building_name == "Water Treatment Plant" and has_adjacent_water(row, col):
        added_water = 40
        if current_weather == "Rain":
            added_water = 60
        elif current_weather == "Drought":
            added_water = 20
        projected_water_supply += added_water
    if building_name == "Hydroelectric Plant" and has_adjacent_dam(row, col):
        projected_energy_generation += 30

    projected_energy_surplus = projected_energy_generation - projected_energy_consumption
    projected_water_surplus = projected_water_supply - projected_water_demand
    projected_employed = min(projected_population, projected_jobs)
    projected_unemployed = max(0, projected_population - projected_employed)

    warnings = []
    if projected_energy_surplus < 0:
        warnings.append("The city would have an energy deficit / blackout.")
    if projected_water_surplus < 0:
        warnings.append("The city would have a water shortage.")
    if projected_pollution > pollution:
        warnings.append("Pollution would increase.")
    if projected_unemployed > max(0, population - min(population, jobs_before)):
        warnings.append("Unemployment would increase.")
    if building_name == "Water Treatment Plant" and not has_adjacent_water(row, col):
        warnings.append("This treatment plant has no adjacent water block, so it produces no water.")
    if building_name == "Hydroelectric Plant" and not has_adjacent_dam(row, col):
        warnings.append("This hydroelectric plant has no adjacent dam wall, so it produces no power.")

    return {
        "building": building_name,
        "location": {"row": row + 1, "column": col + 1},
        "cost": building["cost"],
        "before": {
            "population": population,
            "pollution": pollution,
            "jobs": jobs_before,
            "energy_surplus": energy_before["surplus"],
            "water_surplus": water_before["surplus"]
        },
        "after": {
            "population": projected_population,
            "pollution": projected_pollution,
            "jobs": projected_jobs,
            "energy_surplus": projected_energy_surplus,
            "water_surplus": projected_water_surplus,
            "unemployed": projected_unemployed
        },
        "changes": {
            "population": building["population"],
            "pollution": building["pollution"],
            "jobs": building["jobs"],
            "energy": building["energy"],
            "water_demand": building["water"]
        },
        "warnings": warnings,
        "weather": current_weather,
        "instruction": (
            "Act as the SUPERCITY AI Urban Planner. Evaluate this proposed building using only the supplied before/after simulation values. "
            "Explain the trade-offs, identify the most important risk (if any), and give one practical recommendation. "
            "Do not invent numbers. Be concise and address the player directly."
        )
    }

def run_planner_ai(scenario, stats_snapshot, generation):
    global planner_result, planner_error, planner_busy

    try:
        stats_snapshot["AI_URBAN_PLANNER_SCENARIO"] = scenario
        stats_snapshot["AI_URBAN_PLANNER_INSTRUCTION"] = scenario["instruction"]

        result = analyze_city(stats_snapshot)

        with ai_lock:
            if generation == planner_generation:
                planner_result = result
                planner_error = None

    except Exception as error:
        with ai_lock:
            if generation == planner_generation:
                planner_error = str(error)
                planner_result = None

    finally:
        with ai_lock:
            if generation == planner_generation:
                planner_busy = False

def request_planner_ai(building_name, row, col):
    global planner_busy, planner_error, planner_result, planner_scenario

    scenario = build_planning_scenario(building_name, row, col)

    if scenario is None:
        return False

    # Capture city statistics before starting the background thread.
    stats_snapshot = get_city_statistics()

    with ai_lock:
        if planner_busy:
            return False

        planner_busy = True
        planner_error = None
        planner_result = None
        planner_scenario = scenario
        generation = planner_generation

    threading.Thread(
        target=run_planner_ai,
        args=(scenario, stats_snapshot, generation),
        daemon=True
    ).start()

    return True

# Reset City
def start_new_city():
    global city_grid, water_grid, dam_grid
    global money, population, pollution
    global current_weather, weather_timer
    global tax_collected, last_tax_time
    global selected_building, tool_message
    global ai_scroll, ai_last_request
    global ai_result, ai_error
    global buses, bus_trips, bus_deployment_index
    global planner_generation
    global planner_busy, planner_result, planner_error, planner_scenario
    global waste_accumulated, total_waste_generated
    global total_waste_processed, waste_timer

    city_grid = [[None for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
    water_grid = [[False for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]
    dam_grid = [[False for _ in range(GRID_COLS)] for _ in range(GRID_ROWS)]

    money = 1200
    population = 0
    pollution = 0
    waste_accumulated = 0.0
    total_waste_generated = 0.0
    total_waste_processed = 0.0
    waste_timer = 0.0
    current_weather = "Sunny"
    weather_timer = WEATHER_DURATION
    tax_collected = 0
    last_tax_time = pygame.time.get_ticks()

    selected_building = "House"
    tool_message = "Selected tool: House"
    buses = []
    bus_trips = 0
    bus_deployment_index = 0
    reset_passengers()

    ai_scroll = 0
    ai_last_request = 0

    with ai_lock:
        ai_result = None
        ai_error = None
        ai_busy = False

        planner_generation += 1
        planner_busy = False
        planner_result = None
        planner_error = None
        planner_scenario = None


# Place Building
def place_building(row, col):
    global money, population, pollution

    if city_grid[row][col] is not None or water_grid[row][col]:
        return

    if selected_building == "Bus Stop" and not has_adjacent_road(row, col):
        print("Bus Stop must be placed beside a road!", flush=True)
        return

    building = buildings[selected_building]
    cost = building["cost"]

    if game_mode == "normal" and money < cost:
        print("Not enough money!", flush=True)
        return

    city_grid[row][col] = selected_building

    if game_mode == "normal":
        money -= cost

    population += building["population"]
    pollution += building["pollution"]

    if selected_building == "Bus Stop":
        bus_stop_passengers[(row, col)] = 0

    print("Placed:", selected_building, flush=True)


# Place Water
def place_water(row, col):
    global money

    if city_grid[row][col] is not None or water_grid[row][col]:
        return

    if game_mode == "normal" and money < WATER_BLOCK_COST:
        print("Not enough money!", flush=True)
        return

    water_grid[row][col] = True

    if game_mode == "normal":
        money -= WATER_BLOCK_COST


# Place Dam
def place_dam(row, col):
    global money

    if not water_grid[row][col]:
        print("Dam Walls must be placed on Water Blocks!", flush=True)
        return

    if dam_grid[row][col]:
        return

    if game_mode == "normal" and money < DAM_WALL_COST:
        print("Not enough money!", flush=True)
        return

    dam_grid[row][col] = True

    if game_mode == "normal":
        money -= DAM_WALL_COST


# Delete Tile
def delete_tile(row, col):
    global money, population, pollution

    if dam_grid[row][col]:
        dam_grid[row][col] = False
        if game_mode == "normal":
            money += DAM_WALL_COST // 2
        return

    if water_grid[row][col]:
        water_grid[row][col] = False
        if game_mode == "normal":
            money += WATER_BLOCK_COST // 2
        return

    name = city_grid[row][col]
    if name is not None:
        building = buildings[name]

        if game_mode == "normal":
            money += building["cost"] // 2

        population -= building["population"]
        pollution -= building["pollution"]
        city_grid[row][col] = None

        if name == "Bus Stop":
            sync_bus_stops()

        print("Deleted:", name, flush=True)


# Keyboard Handler
def handle_game_key(event):
    global selected_building, ai_last_request, ai_scroll
    global tool_message, tool_message_time

    global planner_mode

    if event.key == pygame.K_p:
        planner_mode = not planner_mode
        tool_message = "AI Planner: click an empty tile to evaluate" if planner_mode else "AI Planner closed"
        tool_message_time = time.monotonic()
        return

    if event.key == pygame.K_v:
        if deploy_bus():
            tool_message = "Bus deployed!"
        else:
            tool_message = "Bus deployment failed. Check the console."
        tool_message_time = time.monotonic()
        return

    if event.key in KEY_TO_TOOL:
        selected_building = KEY_TO_TOOL[event.key]
        tool_message = f"Selected tool: {selected_building}"
        tool_message_time = time.monotonic()
        print(tool_message, flush=True)
        return

    if event.key == pygame.K_r:
        if request_population_ai(get_city_statistics()):
            ai_last_request = time.monotonic()
            ai_scroll = 0
            print("Population AI refresh requested!", flush=True)
        else:
            print("Population AI is already analyzing.", flush=True)


# Start New Game
start_new_city()

def update_waste(delta_time):
    global waste_accumulated
    global total_waste_generated, total_waste_processed
    global waste_timer

    waste_timer += delta_time

    while waste_timer >= WASTE_UPDATE_INTERVAL:
        waste_timer -= WASTE_UPDATE_INTERVAL

        factory_count = sum(row.count("Factory") for row in city_grid)
        supermarket_count = sum(row.count("Supermarket") for row in city_grid)
        recycling_count = sum(row.count("Recycling Centre") for row in city_grid)

        # Generate waste
        generated = (
            population * WASTE_PER_CITIZEN
            + factory_count * FACTORY_WASTE
            + supermarket_count * SUPERMARKET_WASTE
        )

        waste_accumulated += generated
        total_waste_generated += generated

        # Recycling centres process accumulated waste
        recycling_capacity = (
            recycling_count * buildings["Recycling Centre"]["waste_capacity"]
        )

        processed = min(waste_accumulated, recycling_capacity)

        waste_accumulated -= processed
        total_waste_processed += processed

        print(
            f"Waste: +{generated:.1f} generated | "
            f"{processed:.1f} recycled | "
            f"{waste_accumulated:.1f} remaining",
            flush=True
        )

def update_weather(delta_time):
    global current_weather, weather_timer

    weather_timer -= delta_time

    if weather_timer <= 0:
        possible_weather = [
            "Sunny",
            "Rain",
            "Drought",
            "Heatwave",
            "Storm"
        ]

        if current_weather in possible_weather:
            possible_weather.remove(current_weather)

        current_weather = random.choice(possible_weather)
        weather_timer = WEATHER_DURATION

        print("Weather changed to:", current_weather)

# Main Loop
running = True

while running:
    WIDTH, HEIGHT = screen.get_size()
    delta_time = clock.get_time() / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and game_state == "game":
            handle_game_key(event)

            if event.key == pygame.K_h:
                heatmap_enabled = not heatmap_enabled
                tool_message = "Heatmap ON" if heatmap_enabled else "Heatmap OFF"
                tool_message_time = time.monotonic()

            elif event.key == pygame.K_j:
                current_index = HEATMAP_MODES.index(heatmap_mode)
                heatmap_mode = HEATMAP_MODES[
                    (current_index + 1) % len(HEATMAP_MODES)
                ]
                heatmap_enabled = True
                tool_message = f"Heatmap: {heatmap_mode}"
                tool_message_time = time.monotonic()

            _, _, _, ai_panel = get_game_layout()
            if ai_panel.collidepoint(pygame.mouse.get_pos()):
                if event.key == pygame.K_PAGEUP:
                    ai_scroll = max(0, ai_scroll - 150)
                elif event.key == pygame.K_PAGEDOWN:
                    ai_scroll += 150
                elif event.key == pygame.K_UP:
                    ai_scroll = max(0, ai_scroll - 50)
                elif event.key == pygame.K_DOWN:
                    ai_scroll += 50

        if event.type == pygame.MOUSEWHEEL and game_state == "game":
            _, _, _, ai_panel = get_game_layout()
            if ai_panel.collidepoint(pygame.mouse.get_pos()):
                ai_scroll = max(0, ai_scroll - event.y * AI_SCROLL_SPEED)

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state == "menu":
                normal_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 55, 300, 60)
                free_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 130, 300, 60)

                if normal_button.collidepoint(event.pos):
                    game_mode = "normal"
                    game_state = "difficulty"
                elif free_button.collidepoint(event.pos):
                    game_mode = "free"
                    game_state = "difficulty"

            elif game_state == "difficulty":
                difficulty_buttons = {
                    "Easy": pygame.Rect(WIDTH // 2 - 330, HEIGHT // 2 + 65, 200, 90),
                    "Medium": pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 65, 200, 90),
                    "Hard": pygame.Rect(WIDTH // 2 + 130, HEIGHT // 2 + 65, 200, 90)
                }

                for level, button in difficulty_buttons.items():
                    if button.collidepoint(event.pos):
                        difficulty = level
                        game_state = "size"
                        break

            elif game_state == "size":
                size_buttons = {
                    "Small": pygame.Rect(WIDTH // 2 - 330, HEIGHT // 2 + 80, 200, 75),
                    "Medium": pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 80, 200, 75),
                    "Big": pygame.Rect(WIDTH // 2 + 130, HEIGHT // 2 + 80, 200, 75)
                }

                for size, button in size_buttons.items():
                    if button.collidepoint(event.pos):
                        map_size = size
                        GRID_COLS, GRID_ROWS, TILE_SIZE = MAP_SIZES[size]
                        start_new_city()
                        game_state = "game"
                        break

            elif game_state == "game":
                grid_x, grid_y, tile_size, ai_panel = get_game_layout()

                if ai_panel.collidepoint(event.pos):
                    continue

                grid_rect = pygame.Rect(
                    grid_x, grid_y,
                    GRID_COLS * tile_size,
                    GRID_ROWS * tile_size
                )

                if grid_rect.collidepoint(event.pos):
                    col = (event.pos[0] - grid_x) // tile_size
                    row = (event.pos[1] - grid_y) // tile_size

                    if not (0 <= row < GRID_ROWS and 0 <= col < GRID_COLS):
                        continue

                    if planner_mode:
                        if selected_building in buildings:
                            if request_planner_ai(selected_building, row, col):
                                tool_message = f"AI evaluating {selected_building}..."
                                tool_message_time = time.monotonic()
                            else:
                                tool_message = "Cannot evaluate that tile or planner is busy."
                                tool_message_time = time.monotonic()
                        else:
                            tool_message = "Select a building first, then press P."
                            tool_message_time = time.monotonic()
                        planner_mode = False
                    elif selected_building == "Delete":
                        delete_tile(row, col)
                    elif selected_building == "Water Block":
                        place_water(row, col)
                    elif selected_building == "Dam Wall":
                        place_dam(row, col)
                    else:
                        place_building(row, col)

    # Update Simulation
    if game_state == "game":
        update_weather(delta_time)
        update_waste(delta_time)
        update_passenger_generation(delta_time)
        update_buses(delta_time)
    
    # Employment
    available_jobs = get_available_jobs()
    employed = min(population, available_jobs)
    unemployed = max(0, population - employed)
    employment_rate = employed / population * 100 if population > 0 else 0

    # Tax Collection
    current_time = pygame.time.get_ticks()
    if game_state == "game" and current_time - last_tax_time >= TAX_INTERVAL:
        supermarket_count = sum(row.count("Supermarket") for row in city_grid)
        customers = min(
            population,
            int(supermarket_count * CUSTOMERS_PER_SUPERMARKET * get_business_efficiency())
        )
        tax_collected = customers * TAX_PER_CUSTOMER

        if game_mode == "normal":
            money += tax_collected

        last_tax_time = current_time

    # Automatic AI Updates
    if game_state == "game":
        current_ai_time = time.monotonic()
        if current_ai_time - ai_last_request >= AI_UPDATE_INTERVAL:
            if request_population_ai(get_city_statistics()):
                ai_last_request = current_ai_time

    # Draw Background
    screen.fill(BACKGROUND)

    # Main Menu
    if game_state == "menu":
        title = title_font.render("SUPERCITY", True, WHITE)
        subtitle = subtitle_font.render("BUILD SMART. LIVE GREEN.", True, GREEN)
        tagline = small_font.render("Create a city. Protect its future.", True, MUTED)

        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 160))
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, HEIGHT // 2 - 75))
        screen.blit(tagline, (WIDTH // 2 - tagline.get_width() // 2, HEIGHT // 2 - 25))

        normal_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 55, 300, 60)
        free_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 130, 300, 60)

        pygame.draw.rect(screen, GREEN, normal_button, border_radius=12)
        pygame.draw.rect(screen, PANEL, free_button, border_radius=12)

        normal_text = subtitle_font.render("NORMAL MODE", True, BACKGROUND)
        free_text = subtitle_font.render("FREE RUN", True, WHITE)

        screen.blit(normal_text, (normal_button.centerx - normal_text.get_width() // 2,
                                  normal_button.centery - normal_text.get_height() // 2))
        screen.blit(free_text, (free_button.centerx - free_text.get_width() // 2,
                                free_button.centery - free_text.get_height() // 2))

    # Difficulty Menu
    elif game_state == "difficulty":
        title = title_font.render("CHOOSE DIFFICULTY", True, WHITE)
        subtitle = subtitle_font.render("How challenging should your city be?", True, GREEN)

        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 150))
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, HEIGHT // 2 - 65))

        difficulty_buttons = {
            "Easy": pygame.Rect(WIDTH // 2 - 330, HEIGHT // 2 + 65, 200, 90),
            "Medium": pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 65, 200, 90),
            "Hard": pygame.Rect(WIDTH // 2 + 130, HEIGHT // 2 + 65, 200, 90)
        }
        descriptions = {"Easy": "25% job loss", "Medium": "50% job loss", "Hard": "Businesses shut down"}
        colors = {"Easy": GREEN, "Medium": YELLOW, "Hard": RED}

        for level, button in difficulty_buttons.items():
            pygame.draw.rect(screen, PANEL, button, border_radius=12)
            pygame.draw.rect(screen, colors[level], button, width=3, border_radius=12)

            level_text = subtitle_font.render(level.upper(), True, colors[level])
            description_text = small_font.render(descriptions[level], True, WHITE)

            screen.blit(level_text, (button.centerx - level_text.get_width() // 2, button.y + 17))
            screen.blit(description_text, (button.centerx - description_text.get_width() // 2,
                                           button.y + 55))

    # Map Size Menu
    elif game_state == "size":
        title = title_font.render("CHOOSE MAP SIZE", True, WHITE)
        subtitle = subtitle_font.render(
            f"Difficulty: {difficulty} | How big will your city be?", True, GREEN
        )

        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 130))
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, HEIGHT // 2 - 35))

        size_buttons = {
            "Small": pygame.Rect(WIDTH // 2 - 330, HEIGHT // 2 + 80, 200, 75),
            "Medium": pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 80, 200, 75),
            "Big": pygame.Rect(WIDTH // 2 + 130, HEIGHT // 2 + 80, 200, 75)
        }

        for size, button in size_buttons.items():
            pygame.draw.rect(screen, PANEL, button, border_radius=12)
            size_text = subtitle_font.render(size.upper(), True, WHITE)
            screen.blit(size_text, (button.centerx - size_text.get_width() // 2,
                                    button.centery - size_text.get_height() // 2))

    # Main Game
    elif game_state == "game":
        grid_x, grid_y, tile_size, ai_panel = get_game_layout()
        energy_stats = get_energy_statistics()
        water_stats = get_water_statistics()
        blackout = energy_stats["surplus"] < 0
        water_shortage = water_stats["shortage_active"]

        # Top Dashboard: two compact rows, no overlapping labels.
        city_title = subtitle_font.render("SUPERCITY", True, WHITE)
        screen.blit(city_title, (30, 12))

        difficulty_text = small_font.render(f"Difficulty: {difficulty}", True, YELLOW)
        screen.blit(difficulty_text, (180, 17))

        money_label = f"Budget: ${money:,}" if game_mode == "normal" else "Budget: UNLIMITED"
        screen.blit(small_font.render(money_label, True, GREEN), (350, 17))
        screen.blit(small_font.render(f"Population: {population}", True, WHITE), (570, 17))
        screen.blit(small_font.render(f"Pollution: {pollution}", True, WHITE), (770, 17))

        screen.blit(small_font.render(f"Jobs: {available_jobs}", True, GREEN), (30, 48))
        screen.blit(small_font.render(f"Employed: {employed}", True, WHITE), (170, 48))
        screen.blit(small_font.render(f"Unemployed: {unemployed}", True, WHITE), (330, 48))
        screen.blit(small_font.render(f"Employment: {employment_rate:.1f}%", True, GREEN), (530, 48))

        # Energy row
        screen.blit(small_font.render(f"Energy generated: {energy_stats['generated']}", True, GREEN), (30, 82))
        screen.blit(small_font.render(f"Consumed: {energy_stats['consumed']}", True, WHITE), (250, 82))

        surplus = energy_stats["surplus"]
        if surplus > 0:
            balance_label, balance_color = f"Surplus: {surplus}", GREEN
        elif surplus < 0:
            balance_label, balance_color = f"Shortage: {abs(surplus)}", RED
        else:
            balance_label, balance_color = "Balanced", WHITE

        screen.blit(small_font.render(balance_label, True, balance_color), (430, 82))
        screen.blit(small_font.render("POWER: BLACKOUT" if blackout else "POWER: STABLE",
                                      True, RED if blackout else GREEN), (590, 82))
        screen.blit(small_font.render(f"Renewable: {energy_stats['renewable_percentage']:.1f}%",
                                      True, GREEN), (790, 82))

        # Water row
        screen.blit(small_font.render(f"Water supply: {water_stats['supply']}", True, BLUE), (30, 115))
        screen.blit(small_font.render(f"Water demand: {water_stats['demand']}", True, WHITE), (230, 115))
        screen.blit(small_font.render("WATER: SHORTAGE" if water_shortage else "WATER: SUFFICIENT",
                                      True, RED if water_shortage else GREEN), (440, 115))
        screen.blit(small_font.render(f"Hydro: {energy_stats['hydroelectric_generated']}",
                                      True, BLUE), (700, 115))

        weather_colors = {
            "Sunny": YELLOW,
            "Rain": BLUE,
            "Drought": (220, 150, 70),
            "Heatwave": RED,
            "Storm": (170, 150, 220)
        }
        weather_label = f"Weather: {current_weather} ({weather_timer:.0f}s)"
        screen.blit(small_font.render(weather_label, True, weather_colors[current_weather]),
                    (820, 115))

        # Tool and passenger status strip
        screen.blit(small_font.render(f"Selected: {selected_building.upper()}", True, YELLOW), (30, 155))
        waiting_count = sum(bus_stop_passengers.values())
        onboard_count = sum(bus["passengers"] for bus in buses)
        screen.blit(small_font.render(f"Waiting: {waiting_count}", True, WHITE), (300, 155))
        screen.blit(small_font.render(f"On buses: {onboard_count}", True, YELLOW), (440, 155))
        screen.blit(small_font.render(f"Transported: {passengers_transported}", True, GREEN), (580, 155))
        screen.blit(small_font.render(f"Buses: {len(buses)} | Journeys: {bus_trips}",
                                      True, WHITE), (790, 155))

        if planner_mode:
            planner_hint = f"PLANNER MODE: Click an empty tile to predict placing {selected_building}."
            screen.blit(small_font.render(planner_hint, True, YELLOW), (30, 185))
        elif time.monotonic() - tool_message_time < 3:
            screen.blit(small_font.render(tool_message, True, GREEN), (30, 185))

        # Population AI Panel
        pygame.draw.rect(screen, PANEL, ai_panel, border_radius=10)
        panel_x = ai_panel.x + 12
        panel_width = ai_panel.width - 28

        panel_heading = "AI URBAN PLANNER" if planner_scenario is not None else "POPULATION AI"
        screen.blit(subtitle_font.render(panel_heading, True, GREEN),
                    (panel_x, ai_panel.y + 10))

        with ai_lock:
            current_ai_result = ai_result
            current_ai_error = ai_error
            current_ai_busy = ai_busy
            current_planner_result = planner_result
            current_planner_error = planner_error
            current_planner_busy = planner_busy
            current_planner_scenario = planner_scenario

        content_surface = pygame.Surface((panel_width, 3000))
        content_surface.fill(PANEL)
        content_y = 5

        if current_planner_scenario is not None:
            scenario = current_planner_scenario
            content_y = draw_wrapped_text(content_surface, "AI URBAN PLANNER", subtitle_font, GREEN, 0, content_y, panel_width)
            content_y += 8
            content_y = draw_wrapped_text(content_surface, f"Proposed: {scenario['building']}", small_font, YELLOW, 0, content_y, panel_width)
            content_y = draw_wrapped_text(content_surface, f"Cost: ${scenario['cost']}", small_font, WHITE, 0, content_y, panel_width)
            content_y += 8
            changes = scenario["changes"]
            
            changes = scenario["changes"]
            after = scenario["after"]

            content_y = draw_wrapped_text(
                content_surface, "BUILDING IMPACT COMPARISON",
                small_font, GREEN, 0, content_y, panel_width
            )
            content_y += 8

            before_energy = scenario["before"]["energy_surplus"]
            before_water = scenario["before"]["water_surplus"]
            content_y = draw_wrapped_text(
                content_surface,
                "CURRENT  ->  PROJECTED",
                small_font, YELLOW, 0, content_y, panel_width
            )

            comparisons = [
                ("Energy", before_energy, after["energy_surplus"]),
                ("Water", before_water, after["water_surplus"])
            ]

            for label, before, projected in comparisons:
                color = GREEN if projected >= 0 else RED
                content_y = draw_wrapped_text(
                    content_surface,
                    f"{label}: {before} -> {projected}",
                    small_font, color, 0, content_y, panel_width
                )

            content_y += 8
            content_y = draw_wrapped_text(
                content_surface, "OTHER BUILDING EFFECTS",
                small_font, GREEN, 0, content_y, panel_width
            )

            for label, value in [
                ("Population", changes["population"]),
                ("Pollution", changes["pollution"]),
                ("Jobs", changes["jobs"]),
                ("Water demand", changes["water_demand"])
            ]:
                sign = "+" if value > 0 else ""
                color = RED if (
                    (label == "Pollution" and value > 0)
                    or (label == "Water demand" and value > 0)
                    or (label == "Population" and value < 0)
                    or (label == "Jobs" and value < 0)
                ) else GREEN

                content_y = draw_wrapped_text(
                    content_surface,
                    f"{label}: {sign}{value}",
                    small_font, color, 0, content_y, panel_width
                )
            content_y += 8

            for warning in scenario["warnings"]:
                content_y = draw_wrapped_text(content_surface, "WARNING: " + warning, small_font, RED, 0, content_y, panel_width)
            content_y += 8
            if current_planner_busy:
                content_y = draw_wrapped_text(content_surface, "AI is evaluating this decision...", small_font, YELLOW, 0, content_y, panel_width)
            elif current_planner_result is not None:
                content_y = draw_wrapped_text(content_surface, "AI ANALYSIS", small_font, GREEN, 0, content_y, panel_width)
                content_y = draw_wrapped_text(content_surface, current_planner_result.get("explanation", "No explanation returned."), small_font, WHITE, 0, content_y, panel_width)
                content_y += 5
                content_y = draw_wrapped_text(content_surface, "RECOMMENDATION", small_font, GREEN, 0, content_y, panel_width)
                content_y = draw_wrapped_text(content_surface, current_planner_result.get("suggestion", "Review the projected trade-offs before building."), small_font, WHITE, 0, content_y, panel_width)
            elif current_planner_error:
                content_y = draw_wrapped_text(content_surface, "AI unavailable. The local impact forecast above is still valid. Press R to refresh population AI.", small_font, RED, 0, content_y, panel_width)
        elif current_ai_result is not None:
            content_surface.blit(
                small_font.render(f"Mood: {current_ai_result['mood']}", True, GREEN),
                (0, content_y)
            )
            content_y += 28

            content_surface.blit(
                small_font.render(
                    f"Satisfaction: {current_ai_result['satisfaction']}%",
                    True, WHITE
                ),
                (0, content_y)
            )
            content_y += 35

            content_y = draw_wrapped_text(
                content_surface, "Population feedback:",
                small_font, GREEN, 0, content_y, panel_width
            )
            content_y += 5

            content_y = draw_wrapped_text(
                content_surface, current_ai_result["explanation"],
                small_font, WHITE, 0, content_y, panel_width
            )
            content_y += 20

            content_y = draw_wrapped_text(
                content_surface, "AI Suggestion:",
                small_font, GREEN, 0, content_y, panel_width
            )
            content_y += 5

            content_y = draw_wrapped_text(
                content_surface, current_ai_result["suggestion"],
                small_font, WHITE, 0, content_y, panel_width
            )
        elif current_ai_busy:
            content_y = draw_wrapped_text(
                content_surface, "Analyzing population...",
                small_font, WHITE, 0, content_y, panel_width
            )
        elif current_ai_error:
            content_y = draw_wrapped_text(
                content_surface, "AI connection failed. Press R to retry.",
                small_font, RED, 0, content_y, panel_width
            )
        else:
            content_y = draw_wrapped_text(
                content_surface, "Waiting for analysis...",
                small_font, MUTED, 0, content_y, panel_width
            )

        viewport_top = ai_panel.y + 45
        viewport_bottom = ai_panel.bottom - 35
        viewport_height = max(1, viewport_bottom - viewport_top)
        content_height = content_y + 10
        max_scroll = max(0, content_height - viewport_height)
        ai_scroll = max(0, min(ai_scroll, max_scroll))

        report_view = pygame.Rect(panel_x, viewport_top, panel_width, viewport_height)
        screen.set_clip(report_view)
        screen.blit(content_surface, (panel_x, viewport_top - ai_scroll))
        screen.set_clip(None)

        if max_scroll > 0:
            scrollbar_x = ai_panel.right - 9
            pygame.draw.rect(screen, MUTED,
                             (scrollbar_x, viewport_top, 4, viewport_height),
                             border_radius=3)
            thumb_height = max(25, int(viewport_height * viewport_height / content_height))
            thumb_y = viewport_top + int(
                (viewport_height - thumb_height) * ai_scroll / max_scroll
            )
            pygame.draw.rect(screen, GREEN,
                             (scrollbar_x, thumb_y, 4, thumb_height),
                             border_radius=3)

        screen.blit(small_font.render("Scroll / Page Up / Down", True, MUTED),
                    (panel_x, ai_panel.bottom - 25))

        if heatmap_enabled:
            screen.blit(
                small_font.render(
                    f"HEATMAP: {heatmap_mode} | H: Toggle | J: Change",
                    True, YELLOW
                ),
                (30, 260)
            )

        # City Grid
        heatmap_stops = get_bus_stops()
        heatmap_factories = [
            (r, c)
            for r in range(GRID_ROWS)
            for c in range(GRID_COLS)
            if city_grid[r][c] == "Factory"
        ]
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                tile_x = grid_x + col * tile_size
                tile_y = grid_y + row * tile_size
                tile = pygame.Rect(tile_x, tile_y, tile_size - 3, tile_size - 3)

                tile_color = BLUE if water_grid[row][col] else (65, 105, 85)
                pygame.draw.rect(screen, tile_color, tile, border_radius=4)

                if water_grid[row][col]:
                    pygame.draw.rect(screen, DARK_BLUE, tile.inflate(-7, -7), border_radius=4)

                if dam_grid[row][col]:
                    pygame.draw.rect(screen, DAM_COLOR, tile.inflate(-7, -7), border_radius=3)
                    pygame.draw.line(
                        screen, WHITE,
                        (tile.left + 7, tile.centery),
                        (tile.right - 7, tile.centery), 3
                    )

                building_name = city_grid[row][col]
                if building_name is not None:
                    building_rect = tile.inflate(-10, -10)
                    pygame.draw.rect(
                        screen, buildings[building_name]["color"],
                        building_rect, border_radius=5
                    )

                    if building_name == "Bus Stop":
                        label = building_font.render("BUS", True, BACKGROUND)
                        screen.blit(label, (
                            building_rect.centerx - label.get_width() // 2,
                            building_rect.centery - label.get_height() // 2
                        ))

                    # Passenger waiting count on each stop.
                    if building_name == "Bus Stop":
                        count = bus_stop_passengers.get((row, col), 0)
                        if count > 0:
                            count_text = building_font.render(str(count), True, WHITE)
                            screen.blit(count_text, (tile.right - count_text.get_width() - 2,
                                                     tile.top + 1))
                # CITY PROBLEM HEATMAP
                if heatmap_enabled:
                    building_name = city_grid[row][col]
                    score = 0

                    if heatmap_mode == "Pollution":
                        for fr, fc in heatmap_factories:
                            distance = abs(row - fr) + abs(col - fc)
                            if distance == 0:
                                score = max(score, 100)
                            elif distance == 1:
                                score = max(score, 80)
                            elif distance == 2:
                                score = max(score, 55)
                            elif distance == 3:
                                score = max(score, 30)

                        if building_name == "Park":
                            score = max(0, score - 25)

                    elif heatmap_mode == "Water":
                        if water_grid[row][col]:
                            score = 0
                        elif building_name == "Water Treatment Plant":
                            score = 0 if has_adjacent_water(row, col) else 100
                        elif building_name in buildings:
                            demand = buildings[building_name]["water"]
                            score = 85 if water_shortage and demand > 0 else (
                                45 if demand > 0 else 10
                            )
                        else:
                            score = 70 if water_shortage else 20

                    elif heatmap_mode == "Energy":
                        if building_name in ["Solar Farm", "Hydroelectric Plant"]:
                            score = 10
                        elif building_name in [
                            "House", "Factory", "Supermarket",
                            "Water Treatment Plant"
                        ]:
                            score = 85 if blackout else 45
                        else:
                            score = 20

                    elif heatmap_mode == "Transit":
                        if not heatmap_stops:
                            score = 100
                        else:
                            distance = min(
                                abs(row - sr) + abs(col - sc)
                                for sr, sc in heatmap_stops
                            )
                            score = min(100, distance * 30)

                    if score < 25:
                        heat_color = (40, 220, 90)
                    elif score < 50:
                        heat_color = (230, 220, 40)
                    elif score < 75:
                        heat_color = (255, 145, 30)
                    else:
                        heat_color = (240, 45, 45)

                    overlay = pygame.Surface(
                        (tile.width, tile.height), pygame.SRCALPHA
                    )
                    overlay.fill((*heat_color, 115))
                    screen.blit(overlay, tile.topleft)

        # Draw Buses
        for bus in buses:
            row, col = bus["position"]
            bus_x = int(grid_x + col * tile_size + tile_size // 2)
            bus_y = int(grid_y + row * tile_size + tile_size // 2)
            bus_size = max(12, tile_size // 2)
            bus_rect = pygame.Rect(
                bus_x - bus_size // 2,
                bus_y - bus_size // 2,
                bus_size, bus_size
            )
            pygame.draw.rect(screen, YELLOW, bus_rect, border_radius=5)
            bus_label = building_font.render("B", True, BACKGROUND)
            screen.blit(bus_label, (
                bus_rect.centerx - bus_label.get_width() // 2,
                bus_rect.centery - bus_label.get_height() // 2
            ))

                # Waste Management Dashboard
        waste_color = (
            GREEN if waste_accumulated < 30
            else YELLOW if waste_accumulated < 60
            else RED
        )

        waste_text = small_font.render(
            f"WASTE: {waste_accumulated:.1f} | "
            f"GENERATED: {total_waste_generated:.1f} | "
            f"RECYCLED: {total_waste_processed:.1f}",
            True,
            waste_color
        )

        screen.blit(waste_text, (30, 225))

        # Bottom Controls
        controls_y = HEIGHT - 92
        controls_1 = small_font.render(
            "1 House | 2 Park | 3 Factory | 4 Solar | 5 Road | 6 Supermarket",
            True, WHITE
        )
        controls_2 = small_font.render(
            "7 Water | 8 Dam | 9 Hydro | T Treatment | B Bus | C Recycling | 0 Delete",
            True, BLUE
        )
        controls_3 = small_font.render(
            "V Bus | P AI Planner | R Refresh AI | H Heatmap | J Change Heatmap",
            True, GREEN
        )

        screen.blit(controls_1, (30, controls_y))
        screen.blit(controls_2, (30, controls_y + 23))
        screen.blit(controls_3, (30, controls_y + 46))

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()