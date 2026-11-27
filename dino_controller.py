class DinoController:
    """Детерминированный контроллер: прыжок перед препятствием, приседание под птицей."""

    def __init__(self, env):
        self.env = env
        self.handled = False
        self.target_signature = None
        self.target_last_distance = None
        self.ducking = False
        self.last_action = "RUN"

    @staticmethod
    def _signature(obstacle):
        return (str(obstacle["type"]).upper(), int(obstacle["y"]), int(obstacle["width"]))

    def _update_target_tracking(self, all_obstacles):
        if not self.handled or self.target_signature is None:
            return
        candidates = [
            o for o in all_obstacles
            if self._signature(o) == self.target_signature
            and self.target_last_distance - 60 <= o["distance"] <= self.target_last_distance + 15
        ]
        if candidates:
            target = min(candidates, key=lambda o: abs(o["distance"] - self.target_last_distance))
            self.target_last_distance = target["distance"]
        else:
            # Предыдущее препятствие уже покинуло игровую область.
            self.handled = False
            self.target_signature = None
            self.target_last_distance = None

    def _mark_handled(self, obstacle):
        self.handled = True
        self.target_signature = self._signature(obstacle)
        self.target_last_distance = obstacle["distance"]

    def update(self):
        state = self.env.get_state()
        if state.get("status") == "DEAD":
            self.env.release_duck()
            return state, "GAME OVER"
        if state.get("status") != "OK":
            return state, state.get("status", "WAIT")

        all_obstacles = state["obstacles"]
        self._update_target_tracking(all_obstacles)
        obstacles = [
            o for o in all_obstacles
            if o["distance"] > -o["width"] - state["dino_width"]
        ]

        if self.ducking:
            birds = [o for o in obstacles if "PTERODACTYL" in str(o["type"]).upper()]
            current_bird = min(birds, key=lambda o: o["distance"]) if birds else None
            if current_bird and current_bird["distance"] + current_bird["width"] >= -state["dino_width"] - 10:
                self.env.duck()
                self.last_action = "DUCK"
                return state, f"DUCK | bird gap={current_bird['distance']:.0f}px"
            self.env.release_duck()
            self.ducking = False
            self.handled = False
            self.target_signature = None
            self.target_last_distance = None

        if not obstacles:
            self.last_action = "RUN"
            return state, "RUN"

        obstacle = obstacles[0]
        distance = obstacle["distance"]
        width = obstacle["width"]
        kind = str(obstacle["type"]).upper()
        y = obstacle["y"]
        speed = max(float(state["speed"]), 1.0)

        # Пока динозавр находится в воздухе, повторно прыжок не запускаем.
        if state.get("jumping"):
            self.last_action = "JUMPING"
            return state, "JUMPING"

        if self.handled:
            self.last_action = "TRACK"
            return state, f"TRACK | {kind} {distance:.0f}px"

        trigger_distance = max(170.0, speed * 27.0)
        if distance > trigger_distance:
            self.last_action = "WAIT"
            return state, f"WAIT | {kind} in {distance:.0f}px"

        is_medium_bird = "PTERODACTYL" in kind and 60 <= y <= 90
        if is_medium_bird:
            self.env.duck()
            self.ducking = True
            self._mark_handled(obstacle)
            self.last_action = "DUCK"
            return state, f"DUCK START | bird gap={distance:.0f}px"

        self.env.jump()
        self._mark_handled(obstacle)
        self.last_action = "JUMP"
        return state, f"JUMP | {kind} | gap={distance:.0f}px | speed={speed:.1f}"
